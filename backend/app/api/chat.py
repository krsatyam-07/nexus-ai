import logging
import time
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.engine import get_db
from app.auth.cognito import CurrentUser, get_current_user
from app.auth.users import get_or_create_user
from app.models.models import Conversation, Message
from app.schemas.schemas import ChatRequest, ChatResponse, ConversationOut, MessageOut
from app.services.bedrock import BedrockService

logger = logging.getLogger(__name__)
router = APIRouter()
bedrock = BedrockService()


@router.post("/chat", response_model=ChatResponse)
async def chat(
    body: ChatRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ChatResponse:
    user = await get_or_create_user(db, current_user)
    # Get or create conversation
    if body.conversation_id:
        result = await db.execute(select(Conversation).where(
            Conversation.id == body.conversation_id,
            Conversation.user_id == user.id,
        ))
        conversation = result.scalar_one_or_none()
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
    else:
        conversation = Conversation(
            project_id=body.project_id or "",
            user_id=user.id,
            title=body.message[:50],
        )
        db.add(conversation)
        await db.flush()

    # Fetch message history for context
    history_result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation.id)
        .order_by(Message.created_at)
        .limit(20)
    )
    history = history_result.scalars().all()

    messages = [{"role": m.role, "content": m.content} for m in history]
    messages.append({"role": "user", "content": body.message})

    start = time.monotonic()
    response = await bedrock.chat(messages)
    latency_ms = (time.monotonic() - start) * 1000

    # Persist user message
    db.add(Message(
        conversation_id=conversation.id,
        role="user",
        content=body.message,
    ))
    # Persist assistant message
    assistant_msg = Message(
        conversation_id=conversation.id,
        role="assistant",
        content=response["content"],
        input_tokens=response["input_tokens"],
        output_tokens=response["output_tokens"],
        latency_ms=latency_ms,
    )
    db.add(assistant_msg)
    await db.commit()
    await db.refresh(assistant_msg)

    return ChatResponse(
        conversation_id=conversation.id,
        message_id=assistant_msg.id,
        content=response["content"],
        input_tokens=response["input_tokens"],
        output_tokens=response["output_tokens"],
        latency_ms=latency_ms,
    )


@router.get("/conversations", response_model=list[ConversationOut])
async def list_conversations(
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[Conversation]:
    user = await get_or_create_user(db, current_user)
    result = await db.execute(
        select(Conversation)
        .where(Conversation.user_id == user.id)
        .order_by(Conversation.created_at.desc())
        .limit(50)
    )
    return list(result.scalars().all())


@router.get("/conversations/{conversation_id}/messages", response_model=list[MessageOut])
async def get_messages(
    conversation_id: str,
    current_user: CurrentUser = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[Message]:
    user = await get_or_create_user(db, current_user)
    conversation_result = await db.execute(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.user_id == user.id,
        )
    )
    if conversation_result.scalar_one_or_none() is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at)
    )
    return list(result.scalars().all())

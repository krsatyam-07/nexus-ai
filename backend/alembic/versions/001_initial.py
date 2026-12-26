"""initial schema

Revision ID: 001
Revises:
Create Date: 2026-12-26
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSON

revision = "001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.create_table(
        "users",
        sa.Column("id", sa.String, primary_key=True),
        sa.Column("cognito_sub", sa.String, nullable=False, unique=True),
        sa.Column("email", sa.String, nullable=False, unique=True),
        sa.Column("name", sa.String, default=""),
        sa.Column("created_at", sa.DateTime, nullable=False),
    )

    op.create_table(
        "projects",
        sa.Column("id", sa.String, primary_key=True),
        sa.Column("name", sa.String, nullable=False),
        sa.Column("description", sa.Text, default=""),
        sa.Column("owner_id", sa.String, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime, nullable=False),
        sa.Column("updated_at", sa.DateTime, nullable=False),
    )

    op.create_table(
        "project_members",
        sa.Column("id", sa.String, primary_key=True),
        sa.Column("project_id", sa.String, sa.ForeignKey("projects.id", ondelete="CASCADE")),
        sa.Column("user_id", sa.String, sa.ForeignKey("users.id", ondelete="CASCADE")),
        sa.Column("role", sa.String, default="member"),
        sa.Column("joined_at", sa.DateTime, nullable=False),
    )

    op.create_table(
        "conversations",
        sa.Column("id", sa.String, primary_key=True),
        sa.Column("project_id", sa.String),
        sa.Column("user_id", sa.String, sa.ForeignKey("users.id")),
        sa.Column("title", sa.String, default="New Conversation"),
        sa.Column("created_at", sa.DateTime, nullable=False),
    )

    op.create_table(
        "messages",
        sa.Column("id", sa.String, primary_key=True),
        sa.Column("conversation_id", sa.String, sa.ForeignKey("conversations.id", ondelete="CASCADE")),
        sa.Column("role", sa.String, nullable=False),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("input_tokens", sa.Integer, default=0),
        sa.Column("output_tokens", sa.Integer, default=0),
        sa.Column("latency_ms", sa.Float, default=0.0),
        sa.Column("created_at", sa.DateTime, nullable=False),
    )

    op.create_table(
        "documents",
        sa.Column("id", sa.String, primary_key=True),
        sa.Column("project_id", sa.String, sa.ForeignKey("projects.id", ondelete="CASCADE")),
        sa.Column("filename", sa.String, nullable=False),
        sa.Column("s3_key", sa.String, nullable=False),
        sa.Column("content_type", sa.String, default=""),
        sa.Column("file_size_bytes", sa.Integer, default=0),
        sa.Column("status", sa.String, default="pending"),
        sa.Column("chunk_count", sa.Integer, default=0),
        sa.Column("error_message", sa.Text, default=""),
        sa.Column("uploaded_at", sa.DateTime, nullable=False),
    )

    op.create_table(
        "document_chunks",
        sa.Column("id", sa.String, primary_key=True),
        sa.Column("document_id", sa.String, sa.ForeignKey("documents.id", ondelete="CASCADE")),
        sa.Column("project_id", sa.String, nullable=False),
        sa.Column("chunk_index", sa.Integer, nullable=False),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("embedding", sa.Text, nullable=False),  # vector stored as text, cast in queries
        sa.Column("metadata", JSON, default=dict),
        sa.Column("created_at", sa.DateTime, nullable=False),
    )

    op.create_table(
        "workflow_runs",
        sa.Column("id", sa.String, primary_key=True),
        sa.Column("project_id", sa.String, sa.ForeignKey("projects.id", ondelete="CASCADE")),
        sa.Column("user_id", sa.String, sa.ForeignKey("users.id")),
        sa.Column("user_request", sa.Text, nullable=False),
        sa.Column("status", sa.String, default="pending"),
        sa.Column("result_s3_key", sa.String, default=""),
        sa.Column("state_snapshot", JSON, default=dict),
        sa.Column("error_message", sa.Text, default=""),
        sa.Column("started_at", sa.DateTime, nullable=False),
        sa.Column("completed_at", sa.DateTime, nullable=True),
    )

    op.create_table(
        "audit_events",
        sa.Column("id", sa.String, primary_key=True),
        sa.Column("user_id", sa.String, nullable=False),
        sa.Column("project_id", sa.String, default=""),
        sa.Column("action", sa.String, nullable=False),
        sa.Column("resource_type", sa.String, default=""),
        sa.Column("resource_id", sa.String, default=""),
        sa.Column("metadata", JSON, default=dict),
        sa.Column("created_at", sa.DateTime, nullable=False),
    )

    # Indexes
    op.create_index("ix_project_members_project", "project_members", ["project_id"])
    op.create_index("ix_project_members_user", "project_members", ["user_id"])
    op.create_index("ix_documents_project", "documents", ["project_id"])
    op.create_index("ix_chunks_project", "document_chunks", ["project_id"])


def downgrade() -> None:
    op.drop_table("audit_events")
    op.drop_table("workflow_runs")
    op.drop_table("document_chunks")
    op.drop_table("documents")
    op.drop_table("messages")
    op.drop_table("conversations")
    op.drop_table("project_members")
    op.drop_table("projects")
    op.drop_table("users")

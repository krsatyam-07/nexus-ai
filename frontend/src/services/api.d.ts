declare const api: import("axios").AxiosInstance;
export declare const projectsApi: {
    list: () => Promise<any>;
    create: (name: string, description: string) => Promise<any>;
    get: (id: string) => Promise<any>;
    delete: (id: string) => Promise<import("axios").AxiosResponse<any, any, {}, any>>;
};
export declare const chatApi: {
    send: (message: string, conversationId?: string, projectId?: string) => Promise<any>;
    listConversations: () => Promise<any>;
    getMessages: (conversationId: string) => Promise<any>;
};
export declare const ragApi: {
    uploadDocument: (projectId: string, file: File) => Promise<any>;
    listDocuments: (projectId: string) => Promise<any>;
    deleteDocument: (documentId: string) => Promise<import("axios").AxiosResponse<any, any, {}, any>>;
    query: (query: string, projectId: string, topK?: number) => Promise<any>;
};
export declare const workflowsApi: {
    start: (projectId: string, userRequest: string) => Promise<any>;
    get: (runId: string) => Promise<any>;
    list: (projectId: string) => Promise<any>;
};
export default api;
//# sourceMappingURL=api.d.ts.map
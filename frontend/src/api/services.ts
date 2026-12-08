// src/api/services.ts
import { api } from "./axios";
import type {
  LoginRequest,
  RegisterRequest,
  User,
  Project,
  Collaborator,
  CustomField,
  Page,
  Board,
  Task,
  ProjectCostEvaluation,
  AiEvaluationResponse,
  TokenResponse,
} from "../types";
const url = import.meta.env.VITE_API_BASE_URL || "http://localhost:1313";

export const authService = {
  register: async (data: RegisterRequest) => {
    return api.post<TokenResponse>("/auth/register", data);
  },

  login: async (data: LoginRequest) => {
    return api.post<TokenResponse>("/auth/token", data);
  },

  logout: async () => {
    return api.post("/auth/logout");
  },

  // Отримання поточного юзера [cite: 64]
  me: async () => {
    return api.get<User>("/auth/get_current_user");
  },

  getUserById: async (id: number) => {
    return api.get<User>(`/auth/get_user_by_id`, {
      params: { user_id: id },
    });
  },

  // Посилання для Google Login (для кнопки) [cite: 60]
  googleLoginUrl: `${url}/auth/google/login`,
};

export const projectService = {
  getAll: async () => {
    return api.get<Project[]>("/api/v1/projects/my_projects");
  },

  getOne: async (id: string) => {
    return api.get<Project>(`/api/v1/projects/get_project/${id}`);
  },

  create: async (data: {
    name: string;
    description: string;
    admin_id: number;
    collaborators: Collaborator[];
  }) => {
    return api.post<Project>("/api/v1/projects/create_project", data);
  },

  update: async (
    projectId: string,
    data: {
      name?: string;
      description?: string;
      collaborators?: Collaborator[];
    },
  ) => {
    return api.put<Project>("/api/v1/projects/edit_project", data, {
      params: { project_id: projectId },
    });
  },

  delete: async (projectId: string) => {
    return api.delete<{
      deleted_project: string;
      deleted_pages: number;
      deleted_boards: number;
      deleted_tasks: number;
    }>(`/api/v1/projects/delete_project/${projectId}`);
  },

  getCostEvaluation: async (projectId: string) => {
    return api.get<ProjectCostEvaluation>(
      `/api/v1/projects/get_cost_evaluation/${projectId}`,
    );
  },

  getAiEvaluation: async (projectId: string) => {
    return api.get<AiEvaluationResponse>(
      `/api/v1/projects/get_ai_evaluation/${projectId}`,
    );
  },
};

// --- PAGE SERVICE ---
export const pageService = {
  // [POST] /api/v1/pages/create_page?project_id=... [cite: 365-378]
  create: async (
    projectId: string,
    data: { name: string; description: string },
  ) => {
    return api.post<Page>("/api/v1/pages/create_page", data, {
      params: { project_id: projectId },
    });
  },

  // [GET] /api/v1/pages/get_page/{page_id} [cite: 391-396]
  getOne: async (id: string) => {
    return api.get<Page>(`/api/v1/pages/get_page/${id}`);
  },

  update: async (
    pageId: string,
    data: { name?: string; description?: string },
  ) => {
    return api.put<Page>("/api/v1/pages/edit_page", data, {
      params: { page_id: pageId },
    });
  },

  delete: async (pageId: string) => {
    return api.delete<{
      deleted_page: string;
      deleted_boards: number;
      deleted_tasks: number;
    }>(`/api/v1/pages/delete_page/${pageId}`);
  },
};

// --- BOARD SERVICE ---
export const boardService = {
  // [POST] /api/v1/boards/create_board?page_id=... [cite: 266-279]
  create: async (
    pageId: string,
    data: { name: string; description: string },
  ) => {
    return api.post<Board>("/api/v1/boards/create_board", data, {
      params: { page_id: pageId },
    });
  },

  // [GET] /api/v1/boards/get_board/{board_id} [cite: 293-298]
  getOne: async (id: string) => {
    return api.get<Board>(`/api/v1/boards/get_board/${id}`);
  },

  update: async (
    boardId: string,
    data: { name?: string; description?: string },
  ) => {
    return api.put<Board>("/api/v1/boards/edit_board", data, {
      params: { board_id: boardId },
    });
  },
  delete: async (boardId: string) => {
    return api.delete<{ deled_board: string; deleted_tasks: number }>(
      `/api/v1/boards/delete_board/${boardId}`,
    );
  },
};

// --- TASK SERVICE ---
export const taskService = {
  // [POST] /api/v1/tasks/create_task?board_id=... [cite: 122-140]
  create: async (
    boardId: string,
    data: {
      name: string;
      description: string;
      priority: "low" | "medium" | "high" | "None";
      status: "complete" | "in progress" | "not done";
      tags: string[];
      collaborators: Collaborator[];
      custom_fields: CustomField[];
    },
  ) => {
    return api.post<Task>("/api/v1/tasks/create_task", data, {
      params: { board_id: boardId },
    });
  },

  // [GET] /api/v1/tasks/get_task/{task_id} [cite: 159-164]
  getOne: async (id: string) => {
    return api.get<Task>(`/api/v1/tasks/get_task/${id}`);
  },

  update: async (taskId: string, data: any) => {
    return api.put<Task>("/api/v1/tasks/edit_task", data, {
      params: { task_id: taskId },
    });
  },

  delete: async (taskId: string) => {
    return api.delete<{ deleted_task: string }>(
      `/api/v1/tasks/delete_task/${taskId}`,
    );
  },

  move: async (data: {
    taskId: string;
    boardGiverId: string;
    boardReceiverId: string;
  }) => {
    return api.put<{ status: string }>("/api/v1/tasks/move_task", data);
  },
};

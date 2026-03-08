import {API_BASE} from '@/lib/config';
import type {
  ChatMessage,
  ChatResponseStreamEvent,
  ChatSession,
  DocumentScope,
  DocumentItem,
  EmployeeProfile,
  GeneratedPlanFromDocuments,
  LearningPlan,
  PlanEvidenceResponse,
  ProgressSnapshot,
  User
} from '@/types';

async function request<T>(path: string, token?: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? {Authorization: `Bearer ${token}`} : {}),
      ...(init?.headers ?? {})
    }
  });

  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || 'Request failed');
  }

  if (response.status === 204) {
    return null as T;
  }

  return response.json() as Promise<T>;
}

export async function login(username: string, password: string): Promise<{access_token: string}> {
  return request('/auth/login', undefined, {
    method: 'POST',
    body: JSON.stringify({username, password})
  });
}

export async function fetchMe(token: string): Promise<User> {
  return request('/me', token);
}

export async function listDocuments(token: string): Promise<DocumentItem[]> {
  return request('/documents', token);
}

export async function listTrashedDocuments(token: string): Promise<DocumentItem[]> {
  return request('/documents/trash', token);
}

export async function uploadDocument(token: string, file: File): Promise<DocumentItem> {
  const form = new FormData();
  form.append('file', file);
  const response = await fetch(`${API_BASE}/documents/upload`, {
    method: 'POST',
    headers: {
      Authorization: `Bearer ${token}`
    },
    body: form
  });
  if (!response.ok) {
    throw new Error(await response.text());
  }
  return response.json();
}

export async function ingestDocument(token: string, documentId: number): Promise<void> {
  await request(`/documents/${documentId}/ingest`, token, {method: 'POST'});
}

export async function deleteDocument(token: string, documentId: number): Promise<void> {
  await request(`/documents/${documentId}`, token, {method: 'DELETE'});
}

export async function restoreDocument(token: string, documentId: number): Promise<DocumentItem> {
  return request(`/documents/${documentId}/restore`, token, {method: 'POST'});
}

export async function purgeDocument(token: string, documentId: number): Promise<void> {
  await request(`/documents/${documentId}/purge`, token, {method: 'DELETE'});
}

export async function generatePlan(token: string, title: string, language: string): Promise<LearningPlan> {
  return request('/plans/generate', token, {
    method: 'POST',
    body: JSON.stringify({title, language})
  });
}

export async function generatePlanFromDocuments(
  token: string,
  payload: {title: string; language: string; employee_profile: EmployeeProfile; document_scope?: DocumentScope}
): Promise<GeneratedPlanFromDocuments> {
  return request('/plans/generate-from-documents', token, {
    method: 'POST',
    body: JSON.stringify(payload)
  });
}

export async function listPlans(token: string): Promise<LearningPlan[]> {
  return request('/plans', token);
}

export async function publishPlan(token: string, planId: number): Promise<LearningPlan> {
  return request(`/plans/${planId}/publish`, token, {method: 'POST'});
}

export async function getPlanEvidence(token: string, planId: number): Promise<PlanEvidenceResponse> {
  return request(`/plans/${planId}/evidence`, token);
}

export async function updatePlan(
  token: string,
  planId: number,
  payload: {name: string; description: string; language: string; tasks: any[]}
): Promise<LearningPlan> {
  return request(`/plans/${planId}`, token, {
    method: 'PUT',
    body: JSON.stringify(payload)
  });
}

export async function learnerPlan(token: string): Promise<any> {
  return request('/learner/plan', token);
}

export async function submitAssessment(token: string, id: number, answers: Record<string, string>): Promise<any> {
  return request(`/assessments/${id}/submit`, token, {
    method: 'POST',
    body: JSON.stringify({answers})
  });
}

export async function submitAssignment(token: string, id: number, content: string): Promise<any> {
  return request(`/assignments/${id}/submit`, token, {
    method: 'POST',
    body: JSON.stringify({content})
  });
}

export async function reportProgress(token: string): Promise<ProgressSnapshot> {
  return request('/admin/reports/progress', token);
}

export async function listChatSessions(token: string): Promise<ChatSession[]> {
  return request('/rag/sessions', token);
}

export async function createChatSession(token: string, title?: string): Promise<ChatSession> {
  return request('/rag/sessions', token, {
    method: 'POST',
    body: JSON.stringify({title})
  });
}

export async function listChatMessages(token: string, sessionId: number): Promise<ChatMessage[]> {
  return request(`/rag/sessions/${sessionId}/messages`, token);
}

export async function updateChatSessionTitle(token: string, sessionId: number, title: string): Promise<ChatSession> {
  return request(`/rag/sessions/${sessionId}/title`, token, {
    method: 'POST',
    body: JSON.stringify({title})
  });
}

export async function deleteChatSession(token: string, sessionId: number): Promise<void> {
  await request(`/rag/sessions/${sessionId}`, token, {method: 'DELETE'});
}

export async function streamChat(
  token: string,
  payload: {message: string; display_message?: string; session_id?: number; language: string},
  onEvent: (event: ChatResponseStreamEvent) => void,
  signal?: AbortSignal
): Promise<void> {
  const response = await fetch(`${API_BASE}/rag/chat/stream`, {
    method: 'POST',
    headers: {
      Authorization: `Bearer ${token}`,
      'Content-Type': 'application/json'
    },
    body: JSON.stringify(payload),
    signal
  });

  if (!response.ok || !response.body) {
    throw new Error(await response.text());
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';

  while (true) {
    const {done, value} = await reader.read();
    if (done) {
      break;
    }

    buffer += decoder.decode(value, {stream: true});
    const chunks = buffer.split('\n\n');
    buffer = chunks.pop() ?? '';

    for (const chunk of chunks) {
      const line = chunk
        .split('\n')
        .find((item) => item.startsWith('data:'));
      if (!line) {
        continue;
      }
      const raw = line.replace('data:', '').trim();
      try {
        onEvent(JSON.parse(raw) as ChatResponseStreamEvent);
      } catch {
        onEvent({type: 'error', content: 'Invalid stream event'});
      }
    }
  }
}

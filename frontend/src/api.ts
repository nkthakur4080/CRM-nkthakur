import type {
  Activity,
  ApiList,
  Company,
  Contact,
  Dashboard,
  Deal,
  Invitation,
  InvitationDetail,
  Lead,
  Note,
  OrganizationMember,
  Organization,
  Task,
  TeamMember,
} from "./types";

const API_BASE = import.meta.env.VITE_API_BASE ?? "/api/v1";

type LoginPayload = {
  username: string;
  password: string;
};

export type Session = {
  token: string;
  user: {
    id: number;
    username: string;
    email: string;
  };
  organizations: Organization[];
};

type RequestOptions = {
  method?: string;
  body?: unknown;
};

class ApiClient {
  private token: string | null = localStorage.getItem("crm_token");
  private organizationId: string | null = localStorage.getItem("crm_org_id");

  setSession(session: Session) {
    this.token = session.token;
    this.organizationId = String(session.organizations.find((org) => org.is_default)?.id ?? session.organizations[0]?.id ?? "");
    localStorage.setItem("crm_token", session.token);
    if (this.organizationId) {
      localStorage.setItem("crm_org_id", this.organizationId);
    }
  }

  clearSession() {
    this.token = null;
    this.organizationId = null;
    localStorage.removeItem("crm_token");
    localStorage.removeItem("crm_org_id");
  }

  setOrganization(organizationId: number) {
    this.organizationId = String(organizationId);
    localStorage.setItem("crm_org_id", this.organizationId);
  }

  hasSession() {
    return Boolean(this.token);
  }

  async login(payload: LoginPayload): Promise<Session> {
    const response = await fetch(`${API_BASE}/auth/login/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    if (!response.ok) {
      const data = await response.json().catch(() => ({}));
      throw new Error(data.detail ?? "Unable to sign in.");
    }
    const data = (await response.json()) as Session;
    this.setSession(data);
    return data;
  }

  async logout() {
    if (!this.token) {
      return;
    }
    await fetch(`${API_BASE}/auth/logout/`, {
      method: "POST",
      headers: this.headers(false)
    });
    this.clearSession();
  }

  me() {
    return this.request<Session["user"] & { organizations: Organization[] }>("/auth/me/");
  }

  invitation(token: string) {
    return this.request<InvitationDetail>(`/auth/invitations/${token}/`, { includeAuth: false });
  }

  signup(body: { token: string; username: string; password: string; first_name?: string; last_name?: string }) {
    return this.request<Session>("/auth/signup/", { method: "POST", body, includeAuth: false });
  }

  team() {
    return this.request<TeamMember[]>("/auth/team/");
  }

  invitations() {
    return this.request<Invitation[]>("/auth/invitations/");
  }

  createInvitation(body: { email: string; company?: number | null; contact?: number | null }) {
    return this.request<Invitation>("/auth/invitations/", { method: "POST", body });
  }

  resendInvitation(invitationId: number) {
    return this.request<Invitation>(`/auth/invitations/manage/${invitationId}/resend/`, { method: "POST" });
  }

  revokeInvitation(invitationId: number) {
    return this.request<Invitation>(`/auth/invitations/manage/${invitationId}/revoke/`, { method: "POST" });
  }

  members() {
    return this.request<OrganizationMember[]>("/auth/members/");
  }

  updateMember(memberId: number, body: { role?: string; company?: number | null; contact?: number | null }) {
    return this.request<OrganizationMember>(`/auth/members/${memberId}/`, { method: "PATCH", body });
  }

  deleteMember(memberId: number) {
    return this.request<void>(`/auth/members/${memberId}/`, { method: "DELETE" });
  }

  dashboard() {
    return this.request<Dashboard>("/dashboard/");
  }

  activities() {
    return this.request<ApiList<Activity>>("/activities/");
  }

  companies() {
    return this.request<ApiList<Company>>("/companies/");
  }

  createCompany(body: Partial<Company>) {
    return this.request<Company>("/companies/", { method: "POST", body });
  }

  updateCompany(id: number, body: Partial<Company>) {
    return this.request<Company>(`/companies/${id}/`, { method: "PATCH", body });
  }

  deleteCompany(id: number) {
    return this.request<void>(`/companies/${id}/`, { method: "DELETE" });
  }

  contacts() {
    return this.request<ApiList<Contact>>("/contacts/");
  }

  createContact(body: Partial<Contact>) {
    return this.request<Contact>("/contacts/", { method: "POST", body });
  }

  updateContact(id: number, body: Partial<Contact>) {
    return this.request<Contact>(`/contacts/${id}/`, { method: "PATCH", body });
  }

  deleteContact(id: number) {
    return this.request<void>(`/contacts/${id}/`, { method: "DELETE" });
  }

  leads() {
    return this.request<ApiList<Lead>>("/leads/");
  }

  createLead(body: Partial<Lead>) {
    return this.request<Lead>("/leads/", { method: "POST", body });
  }

  updateLead(id: number, body: Partial<Lead>) {
    return this.request<Lead>(`/leads/${id}/`, { method: "PATCH", body });
  }

  deleteLead(id: number) {
    return this.request<void>(`/leads/${id}/`, { method: "DELETE" });
  }

  convertLead(id: number, body: { deal_name: string; deal_value: string }) {
    return this.request<Lead>(`/leads/${id}/convert/`, { method: "POST", body });
  }

  deals() {
    return this.request<ApiList<Deal>>("/deals/");
  }

  createDeal(body: Partial<Deal>) {
    return this.request<Deal>("/deals/", { method: "POST", body });
  }

  updateDeal(id: number, body: Partial<Deal>) {
    return this.request<Deal>(`/deals/${id}/`, { method: "PATCH", body });
  }

  deleteDeal(id: number) {
    return this.request<void>(`/deals/${id}/`, { method: "DELETE" });
  }

  tasks() {
    return this.request<ApiList<Task>>("/tasks/");
  }

  createTask(body: Partial<Task>) {
    return this.request<Task>("/tasks/", { method: "POST", body });
  }

  updateTask(id: number, body: Partial<Task>) {
    return this.request<Task>(`/tasks/${id}/`, { method: "PATCH", body });
  }

  deleteTask(id: number) {
    return this.request<void>(`/tasks/${id}/`, { method: "DELETE" });
  }

  notes() {
    return this.request<ApiList<Note>>("/notes/");
  }

  createNote(body: Partial<Note>) {
    return this.request<Note>("/notes/", { method: "POST", body });
  }

  updateNote(id: number, body: Partial<Note>) {
    return this.request<Note>(`/notes/${id}/`, { method: "PATCH", body });
  }

  deleteNote(id: number) {
    return this.request<void>(`/notes/${id}/`, { method: "DELETE" });
  }

  private headers(includeJson = true, includeAuth = true) {
    const headers: Record<string, string> = {};
    if (includeAuth && this.token) {
      headers.Authorization = `Token ${this.token}`;
      headers["X-Organization-Id"] = this.organizationId ?? "";
    }
    if (includeJson) {
      headers["Content-Type"] = "application/json";
    }
    return headers;
  }

  private async request<T>(path: string, options: RequestOptions & { includeAuth?: boolean } = {}): Promise<T> {
    const response = await fetch(`${API_BASE}${path}`, {
      method: options.method ?? "GET",
      headers: this.headers(options.body !== undefined, options.includeAuth ?? true),
      body: options.body !== undefined ? JSON.stringify(options.body) : undefined
    });
    if (!response.ok) {
      const data = await response.json().catch(() => ({}));
      const detail = data.detail ?? Object.values(data).flat().join(" ") ?? `Request failed for ${path}`;
      throw new Error(detail);
    }
    if (response.status === 204) {
      return undefined as T;
    }
    return (await response.json()) as T;
  }
}

export const apiClient = new ApiClient();

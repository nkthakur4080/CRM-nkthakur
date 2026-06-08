export type Organization = {
  id: number;
  name: string;
  role: string;
  is_default: boolean;
  company_id?: number | null;
  contact_id?: number | null;
  is_portal?: boolean;
};

export type TeamMember = {
  id: number;
  username: string;
  email: string;
  role: string;
};

export type OrganizationMember = {
  id: number;
  user: number;
  username: string;
  email: string;
  role: string;
  is_default: boolean;
  company?: number | null;
  company_name?: string;
  contact?: number | null;
  contact_name?: string;
  created_at: string;
};

export type Invitation = {
  id: number;
  email: string;
  role: string;
  company?: number | null;
  company_name?: string;
  contact?: number | null;
  contact_name?: string;
  token: string;
  status: string;
  expires_at: string;
  accepted_at?: string | null;
  created_at: string;
};

export type InvitationDetail = {
  organization: string;
  email: string;
  role: string;
  company_name: string;
  contact_name: string;
  is_valid: boolean;
  expires_at: string;
};

export type ApiList<T> = {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
};

export type Company = {
  id: number;
  owner?: number | null;
  owner_name?: string;
  name: string;
  industry: string;
  phone: string;
  website: string;
  description?: string;
};

export type Contact = {
  id: number;
  owner?: number | null;
  owner_name?: string;
  company?: number | null;
  company_name?: string;
  first_name: string;
  last_name: string;
  email: string;
  phone: string;
  job_title?: string;
};

export type Lead = {
  id: number;
  owner?: number | null;
  owner_name?: string;
  first_name: string;
  last_name: string;
  email: string;
  phone?: string;
  company_name: string;
  source: string;
  status: string;
  notes?: string;
  converted_deal?: number | null;
};

export type Deal = {
  id: number;
  owner?: number | null;
  owner_name?: string;
  company?: number | null;
  company_name?: string;
  contact?: number | null;
  contact_name?: string;
  name: string;
  stage: string;
  value: string;
  probability: number;
  expected_close_date?: string | null;
  source?: string;
  description?: string;
};

export type Task = {
  id: number;
  owner?: number | null;
  owner_name?: string;
  assigned_to?: number | null;
  assigned_to_name?: string;
  lead?: number | null;
  deal?: number | null;
  contact?: number | null;
  company?: number | null;
  title: string;
  status: string;
  description?: string;
  due_date: string | null;
};

export type Note = {
  id: number;
  owner?: number | null;
  owner_name?: string;
  lead?: number | null;
  deal?: number | null;
  contact?: number | null;
  company?: number | null;
  body: string;
};

export type Activity = {
  id: number;
  verb: string;
  description: string;
  subject_type: string;
  subject_id: number;
  created_at: string;
  actor_name?: string;
  actor__username?: string;
};

export type Dashboard = {
  counts: {
    companies: number;
    contacts: number;
    leads: number;
    deals: number;
    tasks_open: number;
  };
  pipeline: Array<{
    stage: string;
    total: number;
    value: string | null;
  }>;
  recent_activity: Activity[];
};

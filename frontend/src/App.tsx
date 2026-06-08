import { FormEvent, useEffect, useMemo, useState } from "react";

import { apiClient } from "./api";
import type { Activity, Company, Contact, Dashboard, Deal, Invitation, InvitationDetail, Lead, Note, Organization, OrganizationMember, Task, TeamMember } from "./types";

type TabKey = "dashboard" | "companies" | "contacts" | "leads" | "deals" | "tasks" | "notes" | "invites" | "members";

type WorkspaceData = {
  dashboard: Dashboard | null;
  companies: Company[];
  contacts: Contact[];
  leads: Lead[];
  deals: Deal[];
  tasks: Task[];
  notes: Note[];
  activities: Activity[];
  team: TeamMember[];
  invitations: Invitation[];
  members: OrganizationMember[];
};

const emptyWorkspace: WorkspaceData = {
  dashboard: null,
  companies: [],
  contacts: [],
  leads: [],
  deals: [],
  tasks: [],
  notes: [],
  activities: [],
  team: [],
  invitations: [],
  members: [],
};

const initialCompany = { name: "", industry: "", phone: "", website: "", description: "", owner: "" };
const initialContact = { first_name: "", last_name: "", email: "", phone: "", job_title: "", company: "", owner: "" };
const initialLead = { first_name: "", last_name: "", email: "", phone: "", company_name: "", source: "", status: "new", notes: "", owner: "" };
const initialDeal = { name: "", company: "", contact: "", stage: "qualification", value: "0", probability: "10", expected_close_date: "", source: "", description: "", owner: "" };
const initialTask = { title: "", description: "", due_date: "", status: "todo", assigned_to: "", lead: "", deal: "", contact: "", company: "", owner: "" };
const initialNote = { body: "", lead: "", deal: "", contact: "", company: "", owner: "" };
const initialConversion = { deal_name: "", deal_value: "0" };
const initialInvite = { email: "", company: "", contact: "" };
const initialMemberEdit = { role: "", company: "", contact: "" };

function toOptionalNumber(value: string) {
  return value ? Number(value) : null;
}

function Metric({ label, value }: { label: string; value: number }) {
  return (
    <article className="metric-card">
      <span>{label}</span>
      <strong>{value}</strong>
    </article>
  );
}

export default function App() {
  const [username, setUsername] = useState("admin");
  const [password, setPassword] = useState("admin123");
  const [activeTab, setActiveTab] = useState<TabKey>("dashboard");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [loading, setLoading] = useState(false);
  const [profile, setProfile] = useState<{ username: string; email: string; organizations: Organization[] } | null>(null);
  const [data, setData] = useState<WorkspaceData>(emptyWorkspace);
  const [inviteForm, setInviteForm] = useState(initialInvite);
  const [signupToken] = useState(() => new URLSearchParams(window.location.search).get("invite") ?? "");
  const [invitationDetail, setInvitationDetail] = useState<InvitationDetail | null>(null);
  const [signupForm, setSignupForm] = useState({ username: "", password: "", first_name: "", last_name: "" });
  const [memberEdit, setMemberEdit] = useState(initialMemberEdit);

  const [companyForm, setCompanyForm] = useState(initialCompany);
  const [contactForm, setContactForm] = useState(initialContact);
  const [leadForm, setLeadForm] = useState(initialLead);
  const [dealForm, setDealForm] = useState(initialDeal);
  const [taskForm, setTaskForm] = useState(initialTask);
  const [noteForm, setNoteForm] = useState(initialNote);
  const [convertForm, setConvertForm] = useState(initialConversion);

  const [editingCompanyId, setEditingCompanyId] = useState<number | null>(null);
  const [editingContactId, setEditingContactId] = useState<number | null>(null);
  const [editingLeadId, setEditingLeadId] = useState<number | null>(null);
  const [editingDealId, setEditingDealId] = useState<number | null>(null);
  const [editingTaskId, setEditingTaskId] = useState<number | null>(null);
  const [editingNoteId, setEditingNoteId] = useState<number | null>(null);
  const [convertingLeadId, setConvertingLeadId] = useState<number | null>(null);
  const [editingMemberId, setEditingMemberId] = useState<number | null>(null);
  const activeMembership = useMemo(() => profile?.organizations.find((org) => org.id === Number(localStorage.getItem("crm_org_id"))) ?? profile?.organizations[0] ?? null, [profile]);
  const isPortalUser = Boolean(activeMembership?.is_portal);

  useEffect(() => {
    if (signupToken) {
      void apiClient.invitation(signupToken).then(setInvitationDetail).catch((loadError) => setError(loadError instanceof Error ? loadError.message : "Unable to load invitation."));
      return;
    }
    if (!apiClient.hasSession()) {
      return;
    }
    void loadWorkspace();
  }, [signupToken]);

  async function loadWorkspace() {
    setLoading(true);
    setError("");
    try {
      const [me, dashboard, companies, contacts, leads, deals, tasks, notes, activities, team, invitations, members] = await Promise.all([
        apiClient.me(),
        apiClient.dashboard(),
        apiClient.companies(),
        apiClient.contacts(),
        apiClient.leads(),
        apiClient.deals(),
        apiClient.tasks(),
        apiClient.notes(),
        apiClient.activities(),
        apiClient.team(),
        apiClient.invitations().catch(() => [] as Invitation[]),
        apiClient.members().catch(() => [] as OrganizationMember[]),
      ]);
      setProfile(me);
      setData({ dashboard, companies: companies.results, contacts: contacts.results, leads: leads.results, deals: deals.results, tasks: tasks.results, notes: notes.results, activities: activities.results, team, invitations, members });
    } catch (loadError) {
      setError(loadError instanceof Error ? loadError.message : "Unable to load CRM data.");
    } finally {
      setLoading(false);
    }
  }

  function resetForms() {
    setCompanyForm(initialCompany);
    setContactForm(initialContact);
    setLeadForm(initialLead);
    setDealForm(initialDeal);
    setTaskForm(initialTask);
    setNoteForm(initialNote);
    setConvertForm(initialConversion);
    setInviteForm(initialInvite);
    setMemberEdit(initialMemberEdit);
    setEditingCompanyId(null);
    setEditingContactId(null);
    setEditingLeadId(null);
    setEditingDealId(null);
    setEditingTaskId(null);
    setEditingNoteId(null);
    setConvertingLeadId(null);
    setEditingMemberId(null);
  }

  function onSuccess(message: string) {
    setSuccess(message);
    setError("");
    resetForms();
    void loadWorkspace();
  }

  async function handleLogin(event: FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError("");
    try {
      const session = await apiClient.login({ username, password });
      setProfile({ username: session.user.username, email: session.user.email, organizations: session.organizations });
      await loadWorkspace();
    } catch (loginError) {
      setError(loginError instanceof Error ? loginError.message : "Login failed.");
      setLoading(false);
    }
  }

  async function handleSignup(event: FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError("");
    try {
      const session = await apiClient.signup({ token: signupToken, ...signupForm });
      setProfile({ username: session.user.username, email: session.user.email, organizations: session.organizations });
      window.history.replaceState({}, "", window.location.pathname);
      await loadWorkspace();
    } catch (signupError) {
      setError(signupError instanceof Error ? signupError.message : "Signup failed.");
      setLoading(false);
    }
  }

  async function handleLogout() {
    await apiClient.logout();
    setProfile(null);
    setData(emptyWorkspace);
    resetForms();
  }

  async function submitCompany(event: FormEvent) {
    event.preventDefault();
    try {
      const payload = { ...companyForm, owner: toOptionalNumber(companyForm.owner) };
      if (editingCompanyId) {
        await apiClient.updateCompany(editingCompanyId, payload);
        onSuccess("Company updated.");
      } else {
        await apiClient.createCompany(payload);
        onSuccess("Company created.");
      }
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : "Unable to save company.");
    }
  }

  async function submitContact(event: FormEvent) {
    event.preventDefault();
    try {
      const payload = { ...contactForm, owner: toOptionalNumber(contactForm.owner), company: toOptionalNumber(contactForm.company) };
      if (editingContactId) {
        await apiClient.updateContact(editingContactId, payload);
        onSuccess("Contact updated.");
      } else {
        await apiClient.createContact(payload);
        onSuccess("Contact created.");
      }
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : "Unable to save contact.");
    }
  }

  async function submitLead(event: FormEvent) {
    event.preventDefault();
    try {
      const payload = { ...leadForm, owner: toOptionalNumber(leadForm.owner) };
      if (editingLeadId) {
        await apiClient.updateLead(editingLeadId, payload);
        onSuccess("Lead updated.");
      } else {
        await apiClient.createLead(payload);
        onSuccess("Lead created.");
      }
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : "Unable to save lead.");
    }
  }

  async function submitDeal(event: FormEvent) {
    event.preventDefault();
    try {
      const payload = {
        ...dealForm,
        owner: toOptionalNumber(dealForm.owner),
        company: toOptionalNumber(dealForm.company),
        contact: toOptionalNumber(dealForm.contact),
        probability: Number(dealForm.probability),
      };
      if (editingDealId) {
        await apiClient.updateDeal(editingDealId, payload);
        onSuccess("Deal updated.");
      } else {
        await apiClient.createDeal(payload);
        onSuccess("Deal created.");
      }
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : "Unable to save deal.");
    }
  }

  async function submitTask(event: FormEvent) {
    event.preventDefault();
    try {
      const payload = {
        ...taskForm,
        owner: toOptionalNumber(taskForm.owner),
        assigned_to: toOptionalNumber(taskForm.assigned_to),
        lead: toOptionalNumber(taskForm.lead),
        deal: toOptionalNumber(taskForm.deal),
        contact: toOptionalNumber(taskForm.contact),
        company: toOptionalNumber(taskForm.company),
      };
      if (editingTaskId) {
        await apiClient.updateTask(editingTaskId, payload);
        onSuccess("Task updated.");
      } else {
        await apiClient.createTask(payload);
        onSuccess("Task created.");
      }
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : "Unable to save task.");
    }
  }

  async function submitNote(event: FormEvent) {
    event.preventDefault();
    try {
      const payload = {
        ...noteForm,
        owner: toOptionalNumber(noteForm.owner),
        lead: toOptionalNumber(noteForm.lead),
        deal: toOptionalNumber(noteForm.deal),
        contact: toOptionalNumber(noteForm.contact),
        company: toOptionalNumber(noteForm.company),
      };
      if (editingNoteId) {
        await apiClient.updateNote(editingNoteId, payload);
        onSuccess("Note updated.");
      } else {
        await apiClient.createNote(payload);
        onSuccess("Note added.");
      }
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : "Unable to save note.");
    }
  }

  async function submitLeadConversion(event: FormEvent) {
    event.preventDefault();
    if (!convertingLeadId) {
      return;
    }
    try {
      await apiClient.convertLead(convertingLeadId, convertForm);
      onSuccess("Lead converted into a deal.");
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : "Unable to convert lead.");
    }
  }

  async function deleteItem(action: () => Promise<void>, label: string) {
    try {
      await action();
      onSuccess(`${label} deleted.`);
    } catch (deleteError) {
      setError(deleteError instanceof Error ? deleteError.message : `Unable to delete ${label.toLowerCase()}.`);
    }
  }

  async function submitInvitation(event: FormEvent) {
    event.preventDefault();
    try {
      const invitation = await apiClient.createInvitation({
        email: inviteForm.email,
        company: toOptionalNumber(inviteForm.company),
        contact: toOptionalNumber(inviteForm.contact),
      });
      onSuccess(`Invite created. Share token: ${invitation.token}`);
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : "Unable to create invitation.");
    }
  }

  async function resendInvitation(invitationId: number) {
    try {
      const invitation = await apiClient.resendInvitation(invitationId);
      onSuccess(`Invite resent. New token: ${invitation.token}`);
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : "Unable to resend invitation.");
    }
  }

  async function revokeInvitation(invitationId: number) {
    try {
      await apiClient.revokeInvitation(invitationId);
      onSuccess("Invite revoked.");
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : "Unable to revoke invitation.");
    }
  }

  async function submitMemberUpdate(event: FormEvent) {
    event.preventDefault();
    if (!editingMemberId) {
      return;
    }
    try {
      await apiClient.updateMember(editingMemberId, {
        role: memberEdit.role || undefined,
        company: toOptionalNumber(memberEdit.company),
        contact: toOptionalNumber(memberEdit.contact),
      });
      onSuccess("Member updated.");
    } catch (submitError) {
      setError(submitError instanceof Error ? submitError.message : "Unable to update member.");
    }
  }

  if (signupToken && !profile) {
    return (
      <main className="auth-shell">
        <form className="auth-card" onSubmit={handleSignup}>
          <p className="eyebrow">Portal Signup</p>
          <h1>{invitationDetail?.organization ?? "Organization"} invitation</h1>
          <p className="muted">{invitationDetail ? `Invited as ${invitationDetail.email}${invitationDetail.company_name ? ` for ${invitationDetail.company_name}` : ""}` : "Loading invitation..."}</p>
          {!invitationDetail?.is_valid ? <p className="error">This invitation is invalid or expired.</p> : null}
          <label>Username<input value={signupForm.username} onChange={(event) => setSignupForm({ ...signupForm, username: event.target.value })} disabled={!invitationDetail?.is_valid} /></label>
          <label>Password<input type="password" value={signupForm.password} onChange={(event) => setSignupForm({ ...signupForm, password: event.target.value })} disabled={!invitationDetail?.is_valid} /></label>
          <label>First name<input value={signupForm.first_name} onChange={(event) => setSignupForm({ ...signupForm, first_name: event.target.value })} disabled={!invitationDetail?.is_valid} /></label>
          <label>Last name<input value={signupForm.last_name} onChange={(event) => setSignupForm({ ...signupForm, last_name: event.target.value })} disabled={!invitationDetail?.is_valid} /></label>
          {error ? <p className="error">{error}</p> : null}
          <button type="submit" disabled={loading || !invitationDetail?.is_valid}>{loading ? "Creating account..." : "Create portal account"}</button>
        </form>
      </main>
    );
  }

  if (!profile) {
    return (
      <main className="auth-shell">
        <form className="auth-card" onSubmit={handleLogin}>
          <p className="eyebrow">Python CRM</p>
          <h1>Sign in to your workspace</h1>
          <label>Username<input value={username} onChange={(event) => setUsername(event.target.value)} /></label>
          <label>Password<input type="password" value={password} onChange={(event) => setPassword(event.target.value)} /></label>
          {error ? <p className="error">{error}</p> : null}
          <button type="submit" disabled={loading}>{loading ? "Signing in..." : "Sign in"}</button>
        </form>
      </main>
    );
  }

  const tabButtons: Array<{ key: TabKey; label: string }> = [
    { key: "dashboard", label: isPortalUser ? "Portal" : "Dashboard" },
    ...(!isPortalUser ? [{ key: "companies" as TabKey, label: "Companies" }] : []),
    { key: "contacts", label: "Contacts" },
    { key: "leads", label: "Leads" },
    { key: "deals", label: "Deals" },
    { key: "tasks", label: "Tasks" },
    { key: "notes", label: "Notes" },
    ...(!isPortalUser ? [{ key: "invites" as TabKey, label: "Invites" }] : []),
    ...(!isPortalUser ? [{ key: "members" as TabKey, label: "Members" }] : []),
  ];

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <p className="eyebrow">{isPortalUser ? "Customer Portal" : "CRM Console"}</p>
        <h1>{profile.organizations[0]?.name ?? "Workspace"}</h1>
        <p className="muted">{profile.email}</p>
        <button className="ghost" onClick={handleLogout}>Sign out</button>
        <div className="org-list">
          {profile.organizations.map((organization) => (
            <button key={organization.id} className="org-pill" onClick={() => { apiClient.setOrganization(organization.id); void loadWorkspace(); }}>
              {organization.name} &nbsp;/&nbsp; {organization.role}
            </button>
          ))}
        </div>
        <nav className="tab-list">
          {tabButtons.map((tab) => (
            <button key={tab.key} className={activeTab === tab.key ? "tab active" : "tab"} onClick={() => setActiveTab(tab.key)}>{tab.label}</button>
          ))}
        </nav>
      </aside>
      <section className="content">
        <header className="hero">
          <div>
            <p className="eyebrow">{isPortalUser ? "Your Workspace" : "Workspace"}</p>
            <h2>{isPortalUser ? "Track your contacts, opportunities, tasks, and notes" : "Manage pipeline, relationships, and next actions"}</h2>
          </div>
          <div className="hero-actions">
            <button onClick={() => void loadWorkspace()} disabled={loading}>{loading ? "Refreshing..." : "Refresh"}</button>
          </div>
        </header>
        {error ? <p className="error banner">{error}</p> : null}
        {success ? <p className="success banner">{success}</p> : null}

        {activeTab === "dashboard" ? (
          <>
            {isPortalUser ? <p className="muted">You are signed in as a portal user with read-only access to records linked to your company and contact.</p> : null}
            <section className="metric-grid">
              <Metric label={isPortalUser ? "Your Company" : "Companies"} value={data.dashboard?.counts.companies ?? 0} />
              <Metric label={isPortalUser ? "Your Contacts" : "Contacts"} value={data.dashboard?.counts.contacts ?? 0} />
              <Metric label={isPortalUser ? "Your Leads" : "Leads"} value={data.dashboard?.counts.leads ?? 0} />
              <Metric label={isPortalUser ? "Your Deals" : "Deals"} value={data.dashboard?.counts.deals ?? 0} />
              <Metric label={isPortalUser ? "Open Requests" : "Open tasks"} value={data.dashboard?.counts.tasks_open ?? 0} />
            </section>
            <section className="split-grid">
              <section className="card">
                <div className="card-header"><h3>{isPortalUser ? "Opportunity board" : "Pipeline board"}</h3></div>
                <div className="pipeline-grid">
                  {data.dashboard?.pipeline.map((item) => (
                    <article key={item.stage} className="pipeline-stage">
                      <strong>{item.stage.replace(/_/g, " ")}</strong>
                      <span>{item.total} deals</span>
                      <small>Value: {item.value ?? "0"}</small>
                    </article>
                  ))}
                </div>
              </section>
              <section className="card">
                <div className="card-header"><h3>{isPortalUser ? "Recent updates" : "Recent activity"}</h3></div>
                <ul className="entity-list compact">
                  {data.activities.slice(0, 10).map((activity) => (
                    <li key={activity.id}>
                      <span>{activity.description}</span>
                      <small>{new Date(activity.created_at).toLocaleString()}</small>
                    </li>
                  ))}
                </ul>
              </section>
            </section>
          </>
        ) : null}

        {activeTab === "companies" ? (
          <section className="workspace-grid">
            {!isPortalUser ? <form className="card form-card" onSubmit={submitCompany}>
              <div className="card-header"><h3>{editingCompanyId ? "Edit company" : "New company"}</h3></div>
              <label>Name<input value={companyForm.name} onChange={(event) => setCompanyForm({ ...companyForm, name: event.target.value })} required /></label>
              <label>Industry<input value={companyForm.industry} onChange={(event) => setCompanyForm({ ...companyForm, industry: event.target.value })} /></label>
              <label>Phone<input value={companyForm.phone} onChange={(event) => setCompanyForm({ ...companyForm, phone: event.target.value })} /></label>
              <label>Website<input value={companyForm.website} onChange={(event) => setCompanyForm({ ...companyForm, website: event.target.value })} /></label>
              <label>Description<textarea value={companyForm.description} onChange={(event) => setCompanyForm({ ...companyForm, description: event.target.value })} /></label>
              <label>Owner<select value={companyForm.owner} onChange={(event) => setCompanyForm({ ...companyForm, owner: event.target.value })}><option value="">Current user</option>{data.team.map((member) => <option key={member.id} value={member.id}>{member.username}</option>)}</select></label>
              <div className="row-actions">
                <button className="ghost" type="button" onClick={resetForms}>Reset</button>
                <button type="submit">{editingCompanyId ? "Update company" : "Create company"}</button>
              </div>
            </form> : null}
            <section className="card">
              <div className="card-header"><h3>Company list</h3><span>{data.companies.length}</span></div>
              <ul className="entity-list">
                {data.companies.map((company) => (
                  <li key={company.id}>
                    <div><strong>{company.name}</strong><br/><small>{company.industry || "No industry"} <br/>{company.phone || "No phone"}</small></div>
                    {!isPortalUser ? <div className="row-actions"><button className="ghost" onClick={() => { setEditingCompanyId(company.id); setCompanyForm({ name: company.name, industry: company.industry ?? "", phone: company.phone ?? "", website: company.website ?? "", description: company.description ?? "", owner: company.owner ? String(company.owner) : "" }); }}>Edit</button><button className="danger" onClick={() => void deleteItem(() => apiClient.deleteCompany(company.id), "Company")}>Delete</button></div> : null}
                  </li>
                ))}
              </ul>
            </section>
          </section>
        ) : null}

        {activeTab === "contacts" ? (
          <section className="workspace-grid">
            {!isPortalUser ? <form className="card form-card" onSubmit={submitContact}>
              <div className="card-header"><h3>{editingContactId ? "Edit contact" : "New contact"}</h3></div>
              <label>First name<input value={contactForm.first_name} onChange={(event) => setContactForm({ ...contactForm, first_name: event.target.value })} required /></label>
              <label>Last name<input value={contactForm.last_name} onChange={(event) => setContactForm({ ...contactForm, last_name: event.target.value })} /></label>
              <label>Email<input value={contactForm.email} onChange={(event) => setContactForm({ ...contactForm, email: event.target.value })} /></label>
              <label>Phone<input value={contactForm.phone} onChange={(event) => setContactForm({ ...contactForm, phone: event.target.value })} /></label>
              <label>Job title<input value={contactForm.job_title} onChange={(event) => setContactForm({ ...contactForm, job_title: event.target.value })} /></label>
              <label>Company<select value={contactForm.company} onChange={(event) => setContactForm({ ...contactForm, company: event.target.value })}><option value="">None</option>{data.companies.map((company) => <option key={company.id} value={company.id}>{company.name}</option>)}</select></label>
              <label>Owner<select value={contactForm.owner} onChange={(event) => setContactForm({ ...contactForm, owner: event.target.value })}><option value="">Current user</option>{data.team.map((member) => <option key={member.id} value={member.id}>{member.username}</option>)}</select></label>
              <div className="row-actions">
                <button className="ghost" type="button" onClick={resetForms}>Reset</button>
                <button type="submit">{editingContactId ? "Update contact" : "Create contact"}</button>
              </div>
            </form> : null}
            <section className="card">
              <div className="card-header"><h3>Contact list</h3><span>{data.contacts.length}</span></div>
              <ul className="entity-list">
                {data.contacts.map((contact) => (
                  <li key={contact.id}>
                    <div><strong>{contact.first_name} {contact.last_name}</strong><br/><small>{contact.email || "No email"} &nbsp;/&nbsp; {contact.company_name || "No company"}</small></div>
                    {!isPortalUser ? <div className="row-actions"><button className="ghost" onClick={() => { setEditingContactId(contact.id); setContactForm({ first_name: contact.first_name, last_name: contact.last_name ?? "", email: contact.email ?? "", phone: contact.phone ?? "", job_title: contact.job_title ?? "", company: contact.company ? String(contact.company) : "", owner: contact.owner ? String(contact.owner) : "" }); }}>Edit</button><button className="danger" onClick={() => void deleteItem(() => apiClient.deleteContact(contact.id), "Contact")}>Delete</button></div> : null}
                  </li>
                ))}
              </ul>
            </section>
          </section>
        ) : null}

        {activeTab === "leads" ? (
          <section className="workspace-grid">
            {!isPortalUser ? <form className="card form-card" onSubmit={submitLead}>
              <div className="card-header"><h3>{editingLeadId ? "Edit lead" : "New lead"}</h3></div>
              <label>First name<input value={leadForm.first_name} onChange={(event) => setLeadForm({ ...leadForm, first_name: event.target.value })} required /></label>
              <label>Last name<input value={leadForm.last_name} onChange={(event) => setLeadForm({ ...leadForm, last_name: event.target.value })} /></label>
              <label>Email<input value={leadForm.email} onChange={(event) => setLeadForm({ ...leadForm, email: event.target.value })} /></label>
              <label>Phone<input value={leadForm.phone} onChange={(event) => setLeadForm({ ...leadForm, phone: event.target.value })} /></label>
              <label>Company<input value={leadForm.company_name} onChange={(event) => setLeadForm({ ...leadForm, company_name: event.target.value })} /></label>
              <label>Source<input value={leadForm.source} onChange={(event) => setLeadForm({ ...leadForm, source: event.target.value })} /></label>
              <label>Status<select value={leadForm.status} onChange={(event) => setLeadForm({ ...leadForm, status: event.target.value })}><option value="new">New</option><option value="qualified">Qualified</option><option value="proposal">Proposal</option><option value="won">Won</option><option value="lost">Lost</option></select></label>
              <label>Notes<textarea value={leadForm.notes} onChange={(event) => setLeadForm({ ...leadForm, notes: event.target.value })} /></label>
              <label>Owner<select value={leadForm.owner} onChange={(event) => setLeadForm({ ...leadForm, owner: event.target.value })}><option value="">Current user</option>{data.team.map((member) => <option key={member.id} value={member.id}>{member.username}</option>)}</select></label>
              <div className="row-actions">
                <button className="ghost" type="button" onClick={resetForms}>Reset</button>
                <button type="submit">{editingLeadId ? "Update lead" : "Create lead"}</button>
              </div>
            </form> : null}
            <section className="card stack-card">
              <div className="card-header"><h3>Lead pipeline</h3><span>{data.leads.length}</span></div>
              <ul className="entity-list">
                {data.leads.map((lead) => (
                  <li key={lead.id}>
                    <div><strong>{lead.first_name} {lead.last_name}</strong><small>{lead.company_name || "No company"} &nbsp;/&nbsp; {lead.status}</small></div>
                    {!isPortalUser ? <div className="row-actions wrap"><button className="ghost" onClick={() => { setEditingLeadId(lead.id); setLeadForm({ first_name: lead.first_name, last_name: lead.last_name ?? "", email: lead.email ?? "", phone: lead.phone ?? "", company_name: lead.company_name ?? "", source: lead.source ?? "", status: lead.status, notes: lead.notes ?? "", owner: lead.owner ? String(lead.owner) : "" }); }}>Edit</button><button className="ghost" onClick={() => { setConvertingLeadId(lead.id); setConvertForm({ deal_name: `${lead.first_name} Opportunity`, deal_value: "0" }); }}>Convert</button><button className="danger" onClick={() => void deleteItem(() => apiClient.deleteLead(lead.id), "Lead")}>Delete</button></div> : null}
                  </li>
                ))}
              </ul>
              {!isPortalUser && convertingLeadId ? (
                <form className="inline-form" onSubmit={submitLeadConversion}>
                  <h4>Convert lead #{convertingLeadId}</h4>
                  <label>Deal name<input value={convertForm.deal_name} onChange={(event) => setConvertForm({ ...convertForm, deal_name: event.target.value })} required /></label>
                  <label>Deal value<input value={convertForm.deal_value} onChange={(event) => setConvertForm({ ...convertForm, deal_value: event.target.value })} /></label>
                  <div className="row-actions">
                    <button className="ghost" type="button" onClick={resetForms}>Cancel</button>
                    <button type="submit">Create linked deal</button>
                  </div>
                </form>
              ) : null}
            </section>
          </section>
        ) : null}

        {activeTab === "deals" ? (
          <section className="workspace-grid">
            {!isPortalUser ? <form className="card form-card" onSubmit={submitDeal}>
              <div className="card-header"><h3>{editingDealId ? "Edit deal" : "New deal"}</h3></div>
              <label>Name<input value={dealForm.name} onChange={(event) => setDealForm({ ...dealForm, name: event.target.value })} required /></label>
              <label>Company<select value={dealForm.company} onChange={(event) => setDealForm({ ...dealForm, company: event.target.value })}><option value="">None</option>{data.companies.map((company) => <option key={company.id} value={company.id}>{company.name}</option>)}</select></label>
              <label>Contact<select value={dealForm.contact} onChange={(event) => setDealForm({ ...dealForm, contact: event.target.value })}><option value="">None</option>{data.contacts.map((contact) => <option key={contact.id} value={contact.id}>{contact.first_name} {contact.last_name}</option>)}</select></label>
              <label>Stage<select value={dealForm.stage} onChange={(event) => setDealForm({ ...dealForm, stage: event.target.value })}><option value="qualification">Qualification</option><option value="discovery">Discovery</option><option value="proposal">Proposal</option><option value="negotiation">Negotiation</option><option value="closed_won">Closed won</option><option value="closed_lost">Closed lost</option></select></label>
              <label>Value<input value={dealForm.value} onChange={(event) => setDealForm({ ...dealForm, value: event.target.value })} /></label>
              <label>Probability<input value={dealForm.probability} onChange={(event) => setDealForm({ ...dealForm, probability: event.target.value })} /></label>
              <label>Expected close<input type="date" value={dealForm.expected_close_date} onChange={(event) => setDealForm({ ...dealForm, expected_close_date: event.target.value })} /></label>
              <label>Source<input value={dealForm.source} onChange={(event) => setDealForm({ ...dealForm, source: event.target.value })} /></label>
              <label>Description<textarea value={dealForm.description} onChange={(event) => setDealForm({ ...dealForm, description: event.target.value })} /></label>
              <label>Owner<select value={dealForm.owner} onChange={(event) => setDealForm({ ...dealForm, owner: event.target.value })}><option value="">Current user</option>{data.team.map((member) => <option key={member.id} value={member.id}>{member.username}</option>)}</select></label>
              <div className="row-actions">
                <button className="ghost" type="button" onClick={resetForms}>Reset</button>
                <button type="submit">{editingDealId ? "Update deal" : "Create deal"}</button>
              </div>
            </form> : null}
            <section className="card">
              <div className="card-header"><h3>Deal board</h3><span>{data.deals.length}</span></div>
              <div className="pipeline-grid">
                {["qualification", "discovery", "proposal", "negotiation", "closed_won", "closed_lost"].map((stage) => (
                  <article key={stage} className="pipeline-column">
                    <h4>{stage.replace(/_/g, " ")}</h4>
                    {data.deals.filter((deal) => deal.stage === stage).map((deal) => (
                      <div key={deal.id} className="kanban-card">
                        <strong>{deal.name}</strong>
                        <small>{deal.company_name || "No company"}</small>
                        <small>Value: {deal.value}</small>
                        {!isPortalUser ? <div className="row-actions wrap"><button className="ghost" onClick={() => { setEditingDealId(deal.id); setDealForm({ name: deal.name, company: deal.company ? String(deal.company) : "", contact: deal.contact ? String(deal.contact) : "", stage: deal.stage, value: deal.value, probability: String(deal.probability), expected_close_date: deal.expected_close_date ?? "", source: deal.source ?? "", description: deal.description ?? "", owner: deal.owner ? String(deal.owner) : "" }); }}>Edit</button><button className="danger" onClick={() => void deleteItem(() => apiClient.deleteDeal(deal.id), "Deal")}>Delete</button></div> : null}
                      </div>
                    ))}
                  </article>
                ))}
              </div>
            </section>
          </section>
        ) : null}

        {activeTab === "tasks" ? (
          <section className="workspace-grid">
            {!isPortalUser ? <form className="card form-card" onSubmit={submitTask}>
              <div className="card-header"><h3>{editingTaskId ? "Edit task" : "New task"}</h3></div>
              <label>Title<input value={taskForm.title} onChange={(event) => setTaskForm({ ...taskForm, title: event.target.value })} required /></label>
              <label>Description<textarea value={taskForm.description} onChange={(event) => setTaskForm({ ...taskForm, description: event.target.value })} /></label>
              <label>Status<select value={taskForm.status} onChange={(event) => setTaskForm({ ...taskForm, status: event.target.value })}><option value="todo">To do</option><option value="in_progress">In progress</option><option value="done">Done</option></select></label>
              <label>Due date<input type="date" value={taskForm.due_date} onChange={(event) => setTaskForm({ ...taskForm, due_date: event.target.value })} /></label>
              <label>Assigned to<select value={taskForm.assigned_to} onChange={(event) => setTaskForm({ ...taskForm, assigned_to: event.target.value })}><option value="">Unassigned</option>{data.team.map((member) => <option key={member.id} value={member.id}>{member.username}</option>)}</select></label>
              <label>Lead<select value={taskForm.lead} onChange={(event) => setTaskForm({ ...taskForm, lead: event.target.value })}><option value="">None</option>{data.leads.map((lead) => <option key={lead.id} value={lead.id}>{lead.first_name} {lead.last_name}</option>)}</select></label>
              <label>Deal<select value={taskForm.deal} onChange={(event) => setTaskForm({ ...taskForm, deal: event.target.value })}><option value="">None</option>{data.deals.map((deal) => <option key={deal.id} value={deal.id}>{deal.name}</option>)}</select></label>
              <label>Contact<select value={taskForm.contact} onChange={(event) => setTaskForm({ ...taskForm, contact: event.target.value })}><option value="">None</option>{data.contacts.map((contact) => <option key={contact.id} value={contact.id}>{contact.first_name} {contact.last_name}</option>)}</select></label>
              <label>Company<select value={taskForm.company} onChange={(event) => setTaskForm({ ...taskForm, company: event.target.value })}><option value="">None</option>{data.companies.map((company) => <option key={company.id} value={company.id}>{company.name}</option>)}</select></label>
              <label>Owner<select value={taskForm.owner} onChange={(event) => setTaskForm({ ...taskForm, owner: event.target.value })}><option value="">Current user</option>{data.team.map((member) => <option key={member.id} value={member.id}>{member.username}</option>)}</select></label>
              <div className="row-actions">
                <button className="ghost" type="button" onClick={resetForms}>Reset</button>
                <button type="submit">{editingTaskId ? "Update task" : "Create task"}</button>
              </div>
            </form> : null}
            <section className="card">
              <div className="card-header"><h3>Task board</h3><span>{data.tasks.length}</span></div>
              <ul className="entity-list">
                {data.tasks.map((task) => (
                  <li key={task.id}>
                    <div><strong>{task.title}</strong><small>{task.status} &nbsp;/&nbsp; {task.assigned_to_name || "Unassigned"}</small></div>
                    {!isPortalUser ? <div className="row-actions wrap"><button className="ghost" onClick={() => { setEditingTaskId(task.id); setTaskForm({ title: task.title, description: task.description ?? "", due_date: task.due_date ?? "", status: task.status, assigned_to: task.assigned_to ? String(task.assigned_to) : "", lead: task.lead ? String(task.lead) : "", deal: task.deal ? String(task.deal) : "", contact: task.contact ? String(task.contact) : "", company: task.company ? String(task.company) : "", owner: task.owner ? String(task.owner) : "" }); }}>Edit</button><button className="danger" onClick={() => void deleteItem(() => apiClient.deleteTask(task.id), "Task")}>Delete</button></div> : null}
                  </li>
                ))}
              </ul>
            </section>
          </section>
        ) : null}

        {activeTab === "notes" ? (
          <section className="workspace-grid">
            {!isPortalUser ? <form className="card form-card" onSubmit={submitNote}>
              <div className="card-header"><h3>{editingNoteId ? "Edit note" : "New note"}</h3></div>
              <label>Note<textarea value={noteForm.body} onChange={(event) => setNoteForm({ ...noteForm, body: event.target.value })} required /></label>
              <label>Lead<select value={noteForm.lead} onChange={(event) => setNoteForm({ ...noteForm, lead: event.target.value })}><option value="">None</option>{data.leads.map((lead) => <option key={lead.id} value={lead.id}>{lead.first_name} {lead.last_name}</option>)}</select></label>
              <label>Deal<select value={noteForm.deal} onChange={(event) => setNoteForm({ ...noteForm, deal: event.target.value })}><option value="">None</option>{data.deals.map((deal) => <option key={deal.id} value={deal.id}>{deal.name}</option>)}</select></label>
              <label>Contact<select value={noteForm.contact} onChange={(event) => setNoteForm({ ...noteForm, contact: event.target.value })}><option value="">None</option>{data.contacts.map((contact) => <option key={contact.id} value={contact.id}>{contact.first_name} {contact.last_name}</option>)}</select></label>
              <label>Company<select value={noteForm.company} onChange={(event) => setNoteForm({ ...noteForm, company: event.target.value })}><option value="">None</option>{data.companies.map((company) => <option key={company.id} value={company.id}>{company.name}</option>)}</select></label>
              <label>Owner<select value={noteForm.owner} onChange={(event) => setNoteForm({ ...noteForm, owner: event.target.value })}><option value="">Current user</option>{data.team.map((member) => <option key={member.id} value={member.id}>{member.username}</option>)}</select></label>
              <div className="row-actions">
                <button className="ghost" type="button" onClick={resetForms}>Reset</button>
                <button type="submit">{editingNoteId ? "Update note" : "Add note"}</button>
              </div>
            </form> : null}
            <section className="card">
              <div className="card-header"><h3>Notes and activity</h3><span>{data.notes.length}</span></div>
              <ul className="entity-list">
                {data.notes.map((note) => (
                  <li key={note.id}>
                    <div><strong>{note.body}</strong><small>Lead {note.lead || "-"} &nbsp;/&nbsp; Deal {note.deal || "-"} &nbsp;/&nbsp; Contact {note.contact || "-"}</small></div>
                    {!isPortalUser ? <div className="row-actions wrap"><button className="ghost" onClick={() => { setEditingNoteId(note.id); setNoteForm({ body: note.body, lead: note.lead ? String(note.lead) : "", deal: note.deal ? String(note.deal) : "", contact: note.contact ? String(note.contact) : "", company: note.company ? String(note.company) : "", owner: note.owner ? String(note.owner) : "" }); }}>Edit</button><button className="danger" onClick={() => void deleteItem(() => apiClient.deleteNote(note.id), "Note")}>Delete</button></div> : null}
                  </li>
                ))}
              </ul>
            </section>
          </section>
        ) : null}
        {activeTab === "invites" ? (
          <section className="workspace-grid">
            <form className="card form-card" onSubmit={submitInvitation}>
              <div className="card-header"><h3>Invite portal user</h3></div>
              <label>Email<input value={inviteForm.email} onChange={(event) => setInviteForm({ ...inviteForm, email: event.target.value })} required /></label>
              <label>Company<select value={inviteForm.company} onChange={(event) => setInviteForm({ ...inviteForm, company: event.target.value })}><option value="">Optional</option>{data.companies.map((company) => <option key={company.id} value={company.id}>{company.name}</option>)}</select></label>
              <label>Contact<select value={inviteForm.contact} onChange={(event) => setInviteForm({ ...inviteForm, contact: event.target.value })}><option value="">Optional</option>{data.contacts.map((contact) => <option key={contact.id} value={contact.id}>{contact.first_name} {contact.last_name}</option>)}</select></label>
              <div className="row-actions">
                <button className="ghost" type="button" onClick={resetForms}>Reset</button>
                <button type="submit">Create invite</button>
              </div>
            </form>
            <section className="card">
              <div className="card-header"><h3>Portal invites</h3><span>{data.invitations.length}</span></div>
              <ul className="entity-list">
                {data.invitations.map((invite) => (
                  <li key={invite.id}>
                    <div>
                      <strong>{invite.email}</strong>
                      <small>{invite.company_name || "No company"} &nbsp;/&nbsp; {invite.status}</small>
                      <small>{window.location.origin}?invite={invite.token}</small>
                    </div>
                    <div className="row-actions wrap">
                      {invite.status !== "accepted" ? <button className="ghost" onClick={() => void resendInvitation(invite.id)}>Resend</button> : null}
                      {invite.status !== "accepted" && invite.status !== "revoked" ? <button className="danger" onClick={() => void revokeInvitation(invite.id)}>Revoke</button> : null}
                    </div>
                  </li>
                ))}
              </ul>
            </section>
          </section>
        ) : null}
        {activeTab === "members" ? (
          <section className="workspace-grid">
            <form className="card form-card" onSubmit={submitMemberUpdate}>
              <div className="card-header"><h3>{editingMemberId ? "Edit member" : "Select member"}</h3></div>
              <label>Role<select value={memberEdit.role} onChange={(event) => setMemberEdit({ ...memberEdit, role: event.target.value })} disabled={!editingMemberId}><option value="">Choose role</option><option value="owner">Owner</option><option value="manager">Manager</option><option value="sales">Sales</option><option value="support">Support</option><option value="portal">Portal</option></select></label>
              <label>Company<select value={memberEdit.company} onChange={(event) => setMemberEdit({ ...memberEdit, company: event.target.value })} disabled={!editingMemberId}><option value="">None</option>{data.companies.map((company) => <option key={company.id} value={company.id}>{company.name}</option>)}</select></label>
              <label>Contact<select value={memberEdit.contact} onChange={(event) => setMemberEdit({ ...memberEdit, contact: event.target.value })} disabled={!editingMemberId}><option value="">None</option>{data.contacts.map((contact) => <option key={contact.id} value={contact.id}>{contact.first_name} {contact.last_name}</option>)}</select></label>
              <div className="row-actions">
                <button className="ghost" type="button" onClick={resetForms}>Reset</button>
                <button type="submit" disabled={!editingMemberId}>Save member</button>
              </div>
            </form>
            <section className="card">
              <div className="card-header"><h3>Organization members</h3><span>{data.members.length}</span></div>
              <ul className="entity-list">
                {data.members.map((member) => (
                  <li key={member.id}>
                    <div>
                      <strong>{member.username}</strong>
                      <small>{member.email}</small>
                      <small>{member.role}{member.company_name ? ` · ${member.company_name}` : ""}{member.contact_name ? ` · ${member.contact_name}` : ""}</small>
                    </div>
                    <div className="row-actions wrap">
                      <button className="ghost" onClick={() => { setEditingMemberId(member.id); setMemberEdit({ role: member.role, company: member.company ? String(member.company) : "", contact: member.contact ? String(member.contact) : "" }); }}>Edit</button>
                      {!member.is_default ? <button className="danger" onClick={() => void deleteItem(() => apiClient.deleteMember(member.id), "Member")}>Remove</button> : null}
                    </div>
                  </li>
                ))}
              </ul>
            </section>
          </section>
        ) : null}
      </section>
    </main>
  );
}

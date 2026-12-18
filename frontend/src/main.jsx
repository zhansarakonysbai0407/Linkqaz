import React, { useEffect, useState } from "react";
import QRCode from "qrcode";
import { createRoot } from "react-dom/client";
import "./style.css";

const API = import.meta.env.VITE_API_URL || "https://linkqaz.onrender.com";

async function api(path, options = {}, token = "") {
  const response = await fetch(`${API}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.headers || {}),
    },
  });
  if (!response.ok) {
    if (response.status === 401 && token) {
      localStorage.removeItem("linkqaz_token");
      window.dispatchEvent(new Event("linkqaz:session-expired"));
    }
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || "Something went wrong. Please try again.");
  }
  return response.status === 204 ? null : response.json();
}

function toDateTimeLocal(value) {
  if (!value) return "";
  const date = new Date(value);
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
}

function linkScheduleStatus(link) {
  if (!link.is_active) return "Inactive";
  const now = Date.now();
  if (link.publish_at && new Date(link.publish_at).getTime() > now) return "Scheduled";
  if (link.expires_at && new Date(link.expires_at).getTime() <= now) return "Expired";
  return "Active";
}

export function PublicProfile({ username }) {
  const [creator, setCreator] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [leadForm, setLeadForm] = useState({ name: "", email: "", message: "", website: "" });
  const [leadBusy, setLeadBusy] = useState(false);
  const [leadSent, setLeadSent] = useState(false);
  const [leadError, setLeadError] = useState("");

  useEffect(() => {
    let active = true;
    api(`/api/v1/creators/${encodeURIComponent(username)}`)
      .then((profile) => { if (active) setCreator(profile); })
      .catch((err) => { if (active) setError(err.message); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [username]);

  useEffect(() => {
    if (!creator) return;
    document.title = creator.social_title || (creator.display_name + " | LinkQaz");
    const description = creator.social_description || creator.bio || ("Visit " + creator.display_name + "'s creator page on LinkQaz.");
    const meta = document.querySelector('meta[name="description"]');
    if (meta) meta.setAttribute("content", description);
  }, [creator]);

  async function submitLead(event) {
    event.preventDefault();
    setLeadBusy(true); setLeadError("");
    try {
      await api("/api/v1/creators/" + encodeURIComponent(username) + "/leads", {
        method: "POST", body: JSON.stringify(leadForm),
      });
      setLeadSent(true);
      setLeadForm({ name: "", email: "", message: "", website: "" });
    } catch (err) { setLeadError(err.message); }
    finally { setLeadBusy(false); }
  }

  return (
    <main className={"public-page theme-" + (creator?.theme || "classic")}>
      <a className="brand public-brand" href="/"><span className="brand-mark">L</span> linkqaz</a>
      {loading ? <p className="public-message">Loading creator page…</p> : error ? (
        <section className="public-card public-empty">
          <p className="eyebrow">LINKQAZ CREATOR</p>
          <h1>Page unavailable.</h1>
          <p className="muted">{error}</p>
          <a className="cta" href="/">Create your own page ↗</a>
        </section>
      ) : (
        <section className="public-card">
          <div className="avatar-mark">{(creator.display_name || creator.username).trim().charAt(0).toUpperCase()}</div>
          <p className="eyebrow">CREATOR ON LINKQAZ</p>
          <h1>{creator.display_name}</h1>
          {creator.bio && <p className="public-bio">{creator.bio}</p>}
          <div className="public-links">
            {creator.links.length ? Object.entries(creator.links.reduce((groups, item) => {
              const key = item.category?.trim() || "Other links";
              (groups[key] ||= []).push(item);
              return groups;
            }, {})).map(([category, items]) => (
              <section className="public-link-group" key={category}>
                <h2>{category}</h2>
                {items.map(item => <a className="public-link-card" key={item.id} href={API + "/r/" + item.id} target="_blank" rel="noopener noreferrer"><span>{item.title}</span><span aria-hidden="true">↗</span></a>)}
              </section>
            )) : <p className="muted">This creator hasn't added any links yet.</p>}
          </div>
          <section className="contact-card">
            <p className="eyebrow">LET'S WORK TOGETHER</p>
            <h2>Contact {creator.display_name}</h2>
            {leadSent ? (
              <div className="lead-success" role="status">
                <strong>Message sent successfully.</strong>
                <p className="muted">Thank you for reaching out. The creator will contact you using the email you provided.</p>
              </div>
            ) : (
              <form onSubmit={submitLead} className="public-lead-form">
                <label>Your name<input value={leadForm.name} onChange={e => setLeadForm({ ...leadForm, name: e.target.value })} maxLength="100" required /></label>
                <label>Email address<input type="email" value={leadForm.email} onChange={e => setLeadForm({ ...leadForm, email: e.target.value })} maxLength="255" required /></label>
                <label>How can we collaborate?<textarea value={leadForm.message} onChange={e => setLeadForm({ ...leadForm, message: e.target.value })} minLength="10" maxLength="2000" rows="4" placeholder="Tell the creator a little about your project..." required /></label>
                <label className="honeypot" aria-hidden="true">Website<input tabIndex="-1" autoComplete="off" value={leadForm.website} onChange={e => setLeadForm({ ...leadForm, website: e.target.value })} /></label>
                {leadError && <p className="feedback error" role="alert">{leadError}</p>}
                <button className="cta full" disabled={leadBusy}>{leadBusy ? "Sending..." : "Send collaboration request ↗"}</button>
              </form>
            )}
          </section>
          <p className="public-footer">Made with <a href="/">LinkQaz</a></p>
        </section>
      )}
    </main>
  );
}

export function DashboardApp() {
  const [token, setToken] = useState(() => localStorage.getItem("linkqaz_token") || "");
  const [creator, setCreator] = useState(null);
  const [mode, setMode] = useState("register");
  const [forgotPassword, setForgotPassword] = useState(false);
  const [resendVerification, setResendVerification] = useState(false);
  const [resetRequestEmail, setResetRequestEmail] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [auth, setAuth] = useState({ email: "", password: "", username: "", display_name: "" });
  const [link, setLink] = useState({ title: "", url: "", category: "", publish_at: "", expires_at: "" });
  const [renameCategory, setRenameCategory] = useState({ old_category: "", new_category: "" });
  const [profile, setProfile] = useState({ display_name: "", bio: "", theme: "classic", social_title: "", social_description: "", social_image_url: "" });
  const [aiBrief, setAiBrief] = useState("");
  const [aiLanguage, setAiLanguage] = useState("English");
  const [aiTone, setAiTone] = useState("professional and friendly");
  const [aiBusy, setAiBusy] = useState(false);
  const [editingLink, setEditingLink] = useState(null);
  const [analytics, setAnalytics] = useState({ total_clicks: 0, links: [] });
  const [analyticsFromDate, setAnalyticsFromDate] = useState("");
  const [analyticsToDate, setAnalyticsToDate] = useState("");
  const [leads, setLeads] = useState([]);
  const [leadStatusFilter, setLeadStatusFilter] = useState("all");
  const [leadFromDate, setLeadFromDate] = useState("");
  const [leadToDate, setLeadToDate] = useState("");
  const [telegramChatId, setTelegramChatId] = useState("");
  const [qrCodeUrl, setQrCodeUrl] = useState("");
  const [showDeleteConfirmation, setShowDeleteConfirmation] = useState(false);
  const [deletePassword, setDeletePassword] = useState("");
  const [deleteUsernameConfirmation, setDeleteUsernameConfirmation] = useState("");

  useEffect(() => {
    function handleSessionExpired() {
      setToken("");
      setCreator(null);
      setLeads([]);
      setAnalytics({ total_clicks: 0, links: [] });
      setTelegramChatId("");
      setProfile({ display_name: "", bio: "", theme: "classic", social_title: "", social_description: "", social_image_url: "" });
      setEditingLink(null);
      setError("Your session expired. Please sign in again.");
      setNotice("");
    }
    window.addEventListener("linkqaz:session-expired", handleSessionExpired);
    return () => window.removeEventListener("linkqaz:session-expired", handleSessionExpired);
  }, []);

  useEffect(() => {
    if (!token) return;
    api("/api/v1/auth/me", {}, token)
      .then((data) => {
        setCreator(data);
        setProfile({ display_name: data.display_name, bio: data.bio || "", theme: data.theme || "classic", social_title: data.social_title || "", social_description: data.social_description || "", social_image_url: data.social_image_url || "" });
        api("/api/v1/analytics", {}, token).then(setAnalytics).catch(() => {});
        api("/api/v1/leads", {}, token).then(setLeads).catch(() => {});
        api("/api/v1/creators/" + data.username + "/telegram", {}, token).then(settings => setTelegramChatId(settings.chat_id || "")).catch(() => {});
      })
      .catch(() => {
        localStorage.removeItem("linkqaz_token");
        setToken("");
      });
  }, [token]);

  function updateAuth(event) {
    setAuth({ ...auth, [event.target.name]: event.target.value });
  }

  async function submitAuth(event) {
    event.preventDefault();
    setBusy(true); setError(""); setNotice("");
    try {
      const path = mode === "register" ? "/api/v1/auth/register" : "/api/v1/auth/login";
      const payload = mode === "register" ? auth : { email: auth.email, password: auth.password };
      const result = await api(path, { method: "POST", body: JSON.stringify(payload) });
      if (result.verification_required) {
        setNotice(result.message || "Check your email for a verification link before signing in.");
        setMode("login");
        return;
      }
      if (!result.access_token) throw new Error("Authentication response did not include a session token.");
      localStorage.setItem("linkqaz_token", result.access_token);
      setToken(result.access_token);
      setNotice("You're signed in. Welcome to LinkQaz!");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function resendVerificationEmail(event) {
    event.preventDefault();
    setBusy(true); setError(""); setNotice("");
    try {
      const result = await api("/api/v1/auth/verify-email/request", {
        method: "POST",
        body: JSON.stringify({ email: resetRequestEmail || auth.email }),
      });
      setNotice(result.message);
      setResendVerification(false);
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function requestPasswordReset(event) {
    event.preventDefault();
    setBusy(true); setError(""); setNotice("");
    try {
      const result = await api("/api/v1/auth/password-reset/request", {
        method: "POST",
        body: JSON.stringify({ email: resetRequestEmail }),
      });
      setNotice(result.message);
      setForgotPassword(false);
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function addLink(event) {
    event.preventDefault();
    setBusy(true); setError(""); setNotice("");
    try {
      await api(`/api/v1/creators/${creator.username}/links`, {
        method: "POST",
        body: JSON.stringify({ ...link, publish_at: link.publish_at ? new Date(link.publish_at).toISOString() : null, expires_at: link.expires_at ? new Date(link.expires_at).toISOString() : null, position: creator.links.length }),
      }, token);
      const updated = await api("/api/v1/auth/me", {}, token);
      setCreator(updated);
      setAnalytics(await api("/api/v1/analytics", {}, token));
      setLink({ title: "", url: "", category: "", publish_at: "", expires_at: "" });
      setNotice("Link added successfully.");
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function renameLinkCategory(event) {
    event.preventDefault();
    setBusy(true); setError(""); setNotice("");
    try {
      const result = await api("/api/v1/creators/" + creator.username + "/categories/rename", {
        method: "PATCH",
        body: JSON.stringify(renameCategory),
      }, token);
      setCreator(await api("/api/v1/auth/me", {}, token));
      setRenameCategory({ old_category: "", new_category: "" });
      setNotice("Category renamed on " + result.updated_links + " link(s).");
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function saveProfile(event) {
    event.preventDefault();
    setBusy(true); setError(""); setNotice("");
    try {
      const updated = await api(`/api/v1/creators/${creator.username}`, {
        method: "PATCH",
        body: JSON.stringify(profile),
      }, token);
      setCreator(updated);
      setProfile({ display_name: updated.display_name, bio: updated.bio || "", theme: updated.theme || "classic", social_title: updated.social_title || "", social_description: updated.social_description || "", social_image_url: updated.social_image_url || "" });
      setNotice("Profile updated successfully.");
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function saveTelegramSettings(event) {
    event.preventDefault();
    setBusy(true); setError(""); setNotice("");
    try {
      const result = await api("/api/v1/creators/" + creator.username + "/telegram", {
        method: "PATCH",
        body: JSON.stringify({ chat_id: telegramChatId.trim() || null }),
      }, token);
      setTelegramChatId(result.chat_id || "");
      setNotice(result.chat_id ? "Telegram destination saved. New leads will be sent to this chat." : "Creator-specific Telegram destination removed.");
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function updateLeadStatus(leadId, status) {
    setBusy(true); setError(""); setNotice("");
    try {
      const updated = await api("/api/v1/leads/" + leadId, {
        method: "PATCH", body: JSON.stringify({ status }),
      }, token);
      setLeads(current => current.map(item => item.id === leadId ? updated : item));
      setNotice("Lead status updated.");
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  function analyticsQueryPath() {
    const params = new URLSearchParams();
    if (analyticsFromDate) params.set("start_date", analyticsFromDate);
    if (analyticsToDate) params.set("end_date", analyticsToDate);
    const query = params.toString();
    return "/api/v1/analytics" + (query ? "?" + query : "");
  }

  async function applyAnalyticsFilters() {
    setBusy(true); setError(""); setNotice("");
    try {
      const updated = await api(analyticsQueryPath(), {}, token);
      setAnalytics(updated);
      setNotice("Analytics filters applied.");
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function exportAccountData() {
    setBusy(true); setError(""); setNotice("");
    try {
      const response = await fetch(API + "/api/v1/account/export", {
        headers: { Authorization: "Bearer " + token },
      });
      if (!response.ok) {
        const body = await response.json().catch(() => ({}));
        throw new Error(body.detail || "Could not export account data.");
      }
      const blob = await response.blob();
      const objectUrl = window.URL.createObjectURL(blob);
      const downloadLink = document.createElement("a");
      downloadLink.href = objectUrl;
      downloadLink.download = "linkqaz-account-export.json";
      document.body.appendChild(downloadLink);
      downloadLink.click();
      downloadLink.remove();
      window.URL.revokeObjectURL(objectUrl);
      setNotice("Your account data export has been downloaded.");
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function deleteAccount(event) {
    event.preventDefault();
    if (deleteUsernameConfirmation !== creator.username) {
      setError("Enter your exact username to confirm account deletion.");
      return;
    }
    setBusy(true); setError(""); setNotice("");
    try {
      await api("/api/v1/account", {
        method: "DELETE",
        body: JSON.stringify({ password: deletePassword }),
      }, token);
      localStorage.removeItem("linkqaz_token");
      setToken("");
      setCreator(null);
      setLeads([]);
      setAnalytics({ total_clicks: 0, links: [] });
      setShowDeleteConfirmation(false);
      setDeletePassword("");
      setDeleteUsernameConfirmation("");
      setNotice("Your LinkQaz account and associated data have been permanently deleted.");
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function exportAnalyticsCsv() {
    setBusy(true); setError(""); setNotice("");
    try {
      const response = await fetch(API + analyticsQueryPath().replace("/api/v1/analytics", "/api/v1/analytics/export"), {
        headers: { Authorization: "Bearer " + token },
      });
      if (!response.ok) {
        if (response.status === 401) {
          localStorage.removeItem("linkqaz_token");
          window.dispatchEvent(new Event("linkqaz:session-expired"));
        }
        const body = await response.json().catch(() => ({}));
        throw new Error(body.detail || "Could not export analytics.");
      }
      const blob = await response.blob();
      const objectUrl = window.URL.createObjectURL(blob);
      const downloadLink = document.createElement("a");
      downloadLink.href = objectUrl;
      downloadLink.download = "linkqaz-analytics.csv";
      document.body.appendChild(downloadLink);
      downloadLink.click();
      downloadLink.remove();
      window.URL.revokeObjectURL(objectUrl);
      setNotice("Analytics CSV exported.");
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function saveLeadNote(leadId, internalNotes) {
    setBusy(true); setError(""); setNotice("");
    try {
      const updated = await api("/api/v1/leads/" + leadId, {
        method: "PATCH", body: JSON.stringify({ internal_notes: internalNotes }),
      }, token);
      setLeads(current => current.map(item => item.id === leadId ? updated : item));
      setNotice("Private note saved.");
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function generateBio() {
    setAiBusy(true); setError(""); setNotice("");
    try {
      const result = await api("/api/v1/ai/generate-bio", {
        method: "POST",
        body: JSON.stringify({ brief: aiBrief, language: aiLanguage, tone: aiTone }),
      }, token);
      setProfile(current => ({ ...current, bio: result.bio }));
      setNotice("AI bio generated. Review it and save your profile.");
    } catch (err) { setError(err.message); }
    finally { setAiBusy(false); }
  }

  async function saveLink(event) {
    event.preventDefault();
    setBusy(true); setError(""); setNotice("");
    try {
      await api(`/api/v1/links/${editingLink.id}`, {
        method: "PATCH",
        body: JSON.stringify({
          title: editingLink.title,
          url: editingLink.url,
          position: editingLink.position,
          category: editingLink.category?.trim() || null,
          publish_at: editingLink.publish_at ? new Date(editingLink.publish_at).toISOString() : null,
          expires_at: editingLink.expires_at ? new Date(editingLink.expires_at).toISOString() : null,
        }),
      }, token);
      setCreator(await api("/api/v1/auth/me", {}, token));
      setAnalytics(await api("/api/v1/analytics", {}, token));
      setEditingLink(null);
      setNotice("Link updated successfully.");
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function reorderLinks(linkId, direction) {
    const currentIds = creator.links.map(item => item.id);
    const index = currentIds.indexOf(linkId);
    const targetIndex = index + direction;
    if (index < 0 || targetIndex < 0 || targetIndex >= currentIds.length) return;
    [currentIds[index], currentIds[targetIndex]] = [currentIds[targetIndex], currentIds[index]];
    setBusy(true); setError(""); setNotice("");
    try {
      const updated = await api(`/api/v1/creators/${creator.username}/links/reorder`, {
        method: "PATCH",
        body: JSON.stringify({ link_ids: currentIds }),
      }, token);
      setCreator(updated);
      setNotice("Link order saved.");
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function generateQrCode() {
    if (!creator?.is_published) {
      setError("Publish your creator page before generating its QR code.");
      return;
    }
    setBusy(true); setError(""); setNotice("");
    try {
      const publicUrl = window.location.origin + "/u/" + encodeURIComponent(creator.username);
      const dataUrl = await QRCode.toDataURL(publicUrl, {
        width: 512,
        margin: 2,
        errorCorrectionLevel: "H",
      });
      setQrCodeUrl(dataUrl);
      setNotice("QR code generated for your public page.");
    } catch (err) {
      setError("Could not generate the QR code. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  async function publishPage() {
    setBusy(true); setError(""); setNotice("");
    try {
      const updated = await api(`/api/v1/creators/${creator.username}/publish`, { method: "PATCH" }, token);
      setCreator(updated);
      setNotice("Your creator page is now public.");
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function removeLink(id) {
    setBusy(true); setError(""); setNotice("");
    try {
      await api(`/api/v1/links/${id}`, { method: "DELETE" }, token);
      setCreator(await api("/api/v1/auth/me", {}, token));
      setAnalytics(await api("/api/v1/analytics", {}, token));
      setNotice("Link removed.");
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  function logout() {
    localStorage.removeItem("linkqaz_token");
    setToken(""); setCreator(null); setNotice("You have signed out.");
  }

  const visibleLeads = leads.filter(lead => {
    if (leadStatusFilter !== "all" && lead.status !== leadStatusFilter) return false;
    const created = new Date(lead.created_at);
    if (leadFromDate && created < new Date(leadFromDate + "T00:00:00")) return false;
    if (leadToDate && created > new Date(leadToDate + "T23:59:59.999")) return false;
    return true;
  });

  return (
    <main className="page">
      <nav className="nav">
        <a className="brand" href="/"><span className="brand-mark">L</span> linkqaz</a>
        {creator ? <button className="nav-button" onClick={logout}>Sign out</button> : <a className="nav-link" href="#account">Creator account</a>}
      </nav>

      {!creator ? (
        <section className="account-layout" id="account">
          <div className="account-copy">
            <p className="eyebrow">YOUR CREATOR SPACE STARTS HERE</p>
            <h1>Everything you do.<br /><span>One link.</span></h1>
            <p className="intro">Create your page, collect your links, and bring your community together. Made for creators in Kazakhstan.</p>
            <div className="mini-points"><span>✦ A page that is yours</span><span>✦ Your links in one place</span><span>✦ Insights as you grow</span></div>
          </div>
          <div className="auth-card">
            <div className="tabs">
              <button type="button" className={mode === "register" ? "tab active" : "tab"} onClick={() => setMode("register")}>Create account</button>
              <button type="button" className={mode === "login" ? "tab active" : "tab"} onClick={() => setMode("login")}>Sign in</button>
            </div>
            <h2>{mode === "register" ? "Join LinkQaz" : "Welcome back"}</h2>
            <p className="muted">{mode === "register" ? "Set up your creator profile in a minute." : "Sign in to manage your creator page."}</p>
            <form onSubmit={submitAuth}>
            {mode === "register" && <>
              <label>Display name<input name="display_name" value={auth.display_name} onChange={updateAuth} placeholder="Your name" minLength="1" maxLength="100" required /></label>
              <label>Username<input name="username" value={auth.username} onChange={updateAuth} placeholder="yourname" pattern="[A-Za-z0-9_]{3,40}" required /></label>
            </>}
            <label>Email<input name="email" type="email" value={auth.email} onChange={updateAuth} placeholder="you@example.com" required /></label>
            <label>Password<input name="password" type="password" value={auth.password} onChange={updateAuth} placeholder="At least 8 characters" minLength="8" required /></label>
            <button className="cta full" disabled={busy}>{busy ? "Please wait..." : mode === "register" ? "Create my page ↗" : "Sign in ↗"}</button>
            </form>
            {mode === "login" && <button type="button" className="text-action" onClick={() => { setForgotPassword(value => !value); setResetRequestEmail(auth.email); setError(""); }}>{forgotPassword ? "Back to sign in" : "Forgot password?"}</button>}
            {mode === "login" && <button type="button" className="text-action" onClick={() => { setResendVerification(value => !value); setResetRequestEmail(auth.email); setError(""); }}>Resend verification email</button>}
            {resendVerification && (
              <form className="link-form" onSubmit={resendVerificationEmail}>
                <label>Email address<input type="email" value={resetRequestEmail} onChange={e => setResetRequestEmail(e.target.value)} required /></label>
                <button className="save-small" disabled={busy}>Resend verification link</button>
              </form>
            )}
            {forgotPassword && (
              <form className="link-form" onSubmit={requestPasswordReset}>
                <label>Email address<input type="email" value={resetRequestEmail} onChange={e => setResetRequestEmail(e.target.value)} required /></label>
                <button className="save-small" disabled={busy}>Send password reset link</button>
              </form>
            )}
            <p className="fine-print">By continuing, you agree to use LinkQaz responsibly. Keep your password private.</p>
          </div>
        </section>
      ) : (
        <section className="dashboard">
          <div className="dashboard-heading">
            <div><p className="eyebrow">CREATOR DASHBOARD</p><h1>Hey, <span>{creator.display_name.split(" ")[0]}.</span></h1><p className="intro">Manage your public page and the links you share.</p></div>
            <div className={creator.is_published ? "status live" : "status"}>{creator.is_published ? "● Page is public" : "○ Draft page"}</div>
          </div>
          <div className="dashboard-grid">
            <section className="panel">
              <h2>Your page</h2>
              <p className="muted">Your public username is <strong>@{creator.username}</strong>.</p>
              {creator.is_published ? <a className="public-link" href={`/u/${creator.username}`} target="_blank" rel="noreferrer">View your public page ↗</a> : <button className="cta" onClick={publishPage} disabled={busy}>Publish page ↗</button>}
              <p className="fine-print">Your public page: /u/{creator.username}</p>
              <button type="button" className="save-small" onClick={generateQrCode} disabled={busy || !creator.is_published}>Generate QR code</button>
              {qrCodeUrl && <div className="qr-code-preview">
                <img src={qrCodeUrl} alt="QR code for your public creator page" />
                <a className="public-link" href={qrCodeUrl} download={`linkqaz-${creator.username}-qr.png`}>Download QR code</a>
              </div>}
            </section>
            <section className="panel analytics-panel">
              <div className="panel-title"><h2>Link performance</h2><span>{analyticsFromDate || analyticsToDate ? "Filtered range" : "All time"}</span></div>
              <div className="analytics-filters">
                <label>From<input aria-label="Analytics from date" type="date" value={analyticsFromDate} onChange={e => setAnalyticsFromDate(e.target.value)} /></label>
                <label>To<input aria-label="Analytics to date" type="date" value={analyticsToDate} onChange={e => setAnalyticsToDate(e.target.value)} /></label>
                <div className="analytics-actions">
                  <button type="button" className="save-small" onClick={applyAnalyticsFilters} disabled={busy}>Apply dates</button>
                  <button type="button" className="save-small" onClick={exportAnalyticsCsv} disabled={busy}>Export CSV</button>
                </div>
              </div>
              <div className="analytics-total"><strong>{analytics.total_clicks}</strong><span>Total clicks</span></div>
              {analytics.links.length ? analytics.links.map(item => (
                <div className="analytics-row" key={item.link_id}>
                  <span>{item.title}</span><strong>{item.clicks}</strong>
                </div>
              )) : <p className="muted">Clicks will appear here when visitors open your public links.</p>}
            </section>
            <section className="panel">
              <h2>Edit your profile</h2>
              <form onSubmit={saveProfile} className="link-form">
                <label>Display name<input value={profile.display_name} onChange={e => setProfile({ ...profile, display_name: e.target.value })} minLength="1" maxLength="100" required /></label>
                <label>Describe yourself for AI<input value={aiBrief} onChange={e => setAiBrief(e.target.value)} maxLength="1000" placeholder="I am a photographer who creates travel content..." /></label>
                <div className="ai-options">
                  <label>Language<select value={aiLanguage} onChange={e => setAiLanguage(e.target.value)}><option>English</option><option>Russian</option><option>Kazakh</option></select></label>
                  <label>Tone<select value={aiTone} onChange={e => setAiTone(e.target.value)}><option>professional and friendly</option><option>creative and energetic</option><option>minimal and elegant</option><option>warm and personal</option></select></label>
                </div>
                <button type="button" className="cta" onClick={generateBio} disabled={busy || aiBusy || aiBrief.trim().length < 10}>{aiBusy ? "Generating..." : "Generate bio with AI ✦"}</button>
                <p className="fine-print">AI creates a draft. Review and edit it before saving your profile.</p>
                <label>Page theme<select aria-label="Page theme" value={profile.theme} onChange={e => setProfile({ ...profile, theme: e.target.value })}><option value="classic">Classic — dark and lime</option><option value="ocean">Ocean — blue</option><option value="sunset">Sunset — warm</option></select></label>
                <p className="fine-print">Social preview controls how your public page appears when shared in chats and social networks.</p>
                <label>Social preview title<input aria-label="Social preview title" value={profile.social_title} onChange={e => setProfile({ ...profile, social_title: e.target.value })} maxLength="70" placeholder="Leave blank to use your display name" /></label>
                <label>Social preview description<textarea aria-label="Social preview description" value={profile.social_description} onChange={e => setProfile({ ...profile, social_description: e.target.value })} maxLength="200" rows="3" placeholder="A short introduction for shared links" /></label>
                <label>Social preview image URL<input aria-label="Social preview image URL" type="url" value={profile.social_image_url} onChange={e => setProfile({ ...profile, social_image_url: e.target.value })} placeholder="https://example.com/preview.jpg" /></label>
                <p className="fine-print">Use a public HTTPS image URL. Leave blank to omit the preview image.</p>
                <label>Bio<textarea value={profile.bio} onChange={e => setProfile({ ...profile, bio: e.target.value })} maxLength="500" rows="4" placeholder="Tell visitors a little about yourself..." /></label>
                <p className="fine-print">{profile.bio.length}/500 characters</p>
                <button className="cta" disabled={busy}>Save profile</button>
              </form>
            </section>
            <section className="panel">
              <h2>Add a link</h2>
              <form onSubmit={addLink} className="link-form">
                <label>Link title<input value={link.title} onChange={e => setLink({ ...link, title: e.target.value })} placeholder="My portfolio" maxLength="80" required /></label>
                <label>Destination URL<input type="url" value={link.url} onChange={e => setLink({ ...link, url: e.target.value })} placeholder="https://example.com" required /></label>
                <label>Category (optional)<input value={link.category} onChange={e => setLink({ ...link, category: e.target.value })} placeholder="Portfolio, Social, Projects" maxLength="40" /></label>
                <label>Publish at (optional)<input aria-label="Publish link at" type="datetime-local" value={link.publish_at} onChange={e => setLink({ ...link, publish_at: e.target.value })} /></label>
                <label>Expires at (optional)<input aria-label="Expire link at" type="datetime-local" value={link.expires_at} onChange={e => setLink({ ...link, expires_at: e.target.value })} /></label>
                <button className="cta" disabled={busy}>Add link +</button>
              </form>
            </section>
            <section className="panel">
              <h2>Telegram notifications</h2>
              <p className="muted">Connect your own Telegram chat to receive new collaboration requests. Start your LinkQaz bot first, then paste your chat ID here.</p>
              <form onSubmit={saveTelegramSettings} className="link-form">
                <label>Telegram chat ID<input value={telegramChatId} onChange={e => setTelegramChatId(e.target.value)} maxLength="100" placeholder="Example: 123456789" /></label>
                <button className="cta" disabled={busy}>Save Telegram settings</button>
              </form>
              <p className="fine-print">Your chat ID is private to your account. The bot token remains stored only in the backend environment.</p>
            </section>
            <section className="panel">
              <h2>Account & privacy</h2>
              <p className="muted">Download a copy of your profile, links, and collaboration requests, or permanently delete your account.</p>
              <div className="analytics-actions">
                <button type="button" className="save-small" onClick={exportAccountData} disabled={busy}>Export my data (JSON)</button>
                <button type="button" className="remove-button" onClick={() => { setShowDeleteConfirmation(value => !value); setError(""); }} disabled={busy}>Delete account</button>
              </div>
              {showDeleteConfirmation && (
                <form className="link-form" onSubmit={deleteAccount}>
                  <p className="fine-print">This permanently deletes your profile, links, click analytics, collaboration requests, and AI audit records. This cannot be undone.</p>
                  <label>Type @{creator.username} to confirm
                    <input aria-label="Confirm username for account deletion" value={deleteUsernameConfirmation} onChange={event => setDeleteUsernameConfirmation(event.target.value)} required />
                  </label>
                  <label>Current password
                    <input aria-label="Password to confirm account deletion" type="password" value={deletePassword} onChange={event => setDeletePassword(event.target.value)} minLength="8" required />
                  </label>
                  <div className="analytics-actions">
                    <button className="remove-button" disabled={busy || deleteUsernameConfirmation !== creator.username || deletePassword.length < 8}>Permanently delete account</button>
                    <button type="button" className="cancel-small" onClick={() => { setShowDeleteConfirmation(false); setDeletePassword(""); setDeleteUsernameConfirmation(""); }}>Cancel</button>
                  </div>
                </form>
              )}
            </section>
            <section className="panel links-panel leads-panel">
              <div className="panel-title"><h2>Collaboration requests</h2><span>{visibleLeads.length} of {leads.length} requests</span></div>
              <div className="lead-filters">
                <label>Status
                  <select aria-label="Filter leads by status" value={leadStatusFilter} onChange={e => setLeadStatusFilter(e.target.value)}>
                    <option value="all">All statuses</option><option value="new">New</option><option value="contacted">Contacted</option><option value="qualified">Qualified</option><option value="archived">Archived</option><option value="closed">Closed</option>
                  </select>
                </label>
                <label>From
                  <input aria-label="Leads from date" type="date" value={leadFromDate} onChange={e => setLeadFromDate(e.target.value)} />
                </label>
                <label>To
                  <input aria-label="Leads to date" type="date" value={leadToDate} onChange={e => setLeadToDate(e.target.value)} />
                </label>
              </div>
              {leads.length === 0 ? <p className="muted">New messages from your public creator page will appear here.</p> : visibleLeads.length === 0 ? <p className="muted">No requests match these filters.</p> : visibleLeads.map(lead => (
                <article className="lead-item" key={lead.id}>
                  <div className="lead-item-heading">
                    <div><strong>{lead.name}</strong><a href={"mailto:" + lead.email}>{lead.email}</a></div>
                    <span className={"lead-status " + lead.status}>{lead.status}</span>
                  </div>
                  <p>{lead.message}</p>
                  <label className="lead-note">Private internal note<textarea aria-label={"Private note for " + lead.name} value={lead.internal_notes || ""} onChange={e => setLeads(current => current.map(item => item.id === lead.id ? { ...item, internal_notes: e.target.value } : item))} maxLength="2000" rows="2" placeholder="Only visible to you..." /></label>
                  <div className="lead-item-footer">
                    <time>{new Date(lead.created_at).toLocaleString()}</time>
                    <div className="lead-item-actions">
                      <select aria-label={"Status for request from " + lead.name} value={lead.status} onChange={e => updateLeadStatus(lead.id, e.target.value)} disabled={busy}>
                        <option value="new">New</option><option value="contacted">Contacted</option><option value="qualified">Qualified</option><option value="archived">Archived</option><option value="closed">Closed</option>
                      </select>
                      <button className="save-small" type="button" onClick={() => saveLeadNote(lead.id, lead.internal_notes || "")} disabled={busy}>Save note</button>
                    </div>
                  </div>
                </article>
              ))}
            </section>
            <section className="panel">
              <h2>Rename a link category</h2>
              <form className="link-form" onSubmit={renameLinkCategory}>
                <label>Current category<input value={renameCategory.old_category} onChange={e => setRenameCategory({ ...renameCategory, old_category: e.target.value })} maxLength="40" required /></label>
                <label>New category name<input value={renameCategory.new_category} onChange={e => setRenameCategory({ ...renameCategory, new_category: e.target.value })} maxLength="40" required /></label>
                <button className="save-small" disabled={busy || !renameCategory.old_category.trim() || !renameCategory.new_category.trim()}>Rename category</button>
              </form>
            </section>
            <section className="panel links-panel">
              <div className="panel-title"><h2>Your links</h2><span>{creator.links.length} links</span></div>
              {creator.links.length === 0 ? <p className="muted">No links yet. Add your first one above.</p> : creator.links.map(item => (
                <div className="managed-link" key={item.id}>
                  {editingLink?.id === item.id ? (
                    <form className="inline-edit-form" onSubmit={saveLink}>
                      <input aria-label="Link title" value={editingLink.title} onChange={e => setEditingLink({ ...editingLink, title: e.target.value })} maxLength="80" required />
                      <input aria-label="Link URL" type="url" value={editingLink.url} onChange={e => setEditingLink({ ...editingLink, url: e.target.value })} required />
                      <input aria-label="Link category" value={editingLink.category || ""} onChange={e => setEditingLink({ ...editingLink, category: e.target.value })} placeholder="Category (optional)" maxLength="40" />
                      <label>Publish at<input aria-label="Edit publish link at" type="datetime-local" value={editingLink.publish_at || ""} onChange={e => setEditingLink({ ...editingLink, publish_at: e.target.value })} /></label>
                      <label>Expires at<input aria-label="Edit expire link at" type="datetime-local" value={editingLink.expires_at || ""} onChange={e => setEditingLink({ ...editingLink, expires_at: e.target.value })} /></label>
                      <div className="inline-actions">
                        <button className="save-small" disabled={busy}>Save</button>
                        <button type="button" className="cancel-small" onClick={() => setEditingLink(null)}>Cancel</button>
                      </div>
                    </form>
                  ) : (
                    <>
                      <div><strong>{item.title}</strong><span className="muted">{linkScheduleStatus(item)}</span>{item.category && <span className="muted">{item.category}</span>}<a href={item.url} target="_blank" rel="noreferrer">{item.url}</a></div>
                      <div className="managed-actions">
                        <button className="order-button" onClick={() => reorderLinks(item.id, -1)} disabled={busy || creator.links[0]?.id === item.id} aria-label={`Move ${item.title} up`}>↑</button>
                        <button className="order-button" onClick={() => reorderLinks(item.id, 1)} disabled={busy || creator.links[creator.links.length - 1]?.id === item.id} aria-label={`Move ${item.title} down`}>↓</button>
                        <button className="edit-button" onClick={() => setEditingLink({ ...item, publish_at: toDateTimeLocal(item.publish_at), expires_at: toDateTimeLocal(item.expires_at) })} disabled={busy}>Edit</button>
                        <button className="remove-button" onClick={() => removeLink(item.id)} disabled={busy} aria-label={`Remove ${item.title}`}>Remove</button>
                      </div>
                    </>
                  )}
                </div>
              ))}
            </section>
          </div>
        </section>
      )}
      {error && <p className="feedback error" role="alert">{error}</p>}
      {notice && <p className="feedback success" role="status">{notice}</p>}
      <footer>© {new Date().getFullYear()} LinkQaz · Made in Kazakhstan</footer>
    </main>
  );
}

export function EmailVerificationPage() {
  const [message, setMessage] = useState("Verifying your email address…");
  const [error, setError] = useState("");
  useEffect(() => {
    const token = new URLSearchParams(window.location.search).get("token");
    if (!token) { setError("Verification token is missing."); setMessage(""); return; }
    api("/api/v1/auth/verify-email/confirm", {
      method: "POST", body: JSON.stringify({ token }),
    }).then(result => setMessage(result.message))
      .catch(err => { setError(err.message); setMessage(""); });
  }, []);
  return (
    <main className="public-page">
      <section className="public-card">
        <p className="eyebrow">LINKQAZ ACCOUNT</p>
        <h1>Email verification</h1>
        {message && <p role="status">{message}</p>}
        {error && <p className="feedback error" role="alert">{error}</p>}
        <a className="cta" href="/">Go to sign in ↗</a>
      </section>
    </main>
  );
}

export function PasswordResetPage() {
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const token = new URLSearchParams(window.location.search).get("token") || "";
  async function submit(event) {
    event.preventDefault();
    setBusy(true); setError(""); setMessage("");
    try {
      const result = await api("/api/v1/auth/password-reset/confirm", {
        method: "POST",
        body: JSON.stringify({ token, new_password: password }),
      });
      setMessage(result.message);
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }
  return (
    <main className="public-page">
      <section className="public-card">
        <p className="eyebrow">LINKQAZ ACCOUNT</p>
        <h1>Reset password</h1>
        {!token ? <p className="feedback error" role="alert">Password reset token is missing.</p> : message ? <p role="status">{message}</p> : (
          <form className="link-form" onSubmit={submit}>
            <label>New password<input type="password" value={password} onChange={e => setPassword(e.target.value)} minLength="8" maxLength="128" required /></label>
            {error && <p className="feedback error" role="alert">{error}</p>}
            <button className="cta full" disabled={busy}>{busy ? "Updating…" : "Update password"}</button>
          </form>
        )}
        {message && <a className="cta" href="/">Return to sign in ↗</a>}
      </section>
    </main>
  );
}

export function App() {
  if (window.location.pathname === "/verify-email") return <EmailVerificationPage />;
  if (window.location.pathname === "/reset-password") return <PasswordResetPage />;
  const publicMatch = window.location.pathname.match(/^\/u\/([a-zA-Z0-9_]{3,40})\/?$/);
  return publicMatch ? <PublicProfile username={publicMatch[1]} /> : <DashboardApp />;
}


export { api };

const rootElement = document.getElementById("root");
if (rootElement) createRoot(rootElement).render(<App />);

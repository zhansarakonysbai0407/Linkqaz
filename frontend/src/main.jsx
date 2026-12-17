import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

const API = import.meta.env.VITE_API_URL || "http://localhost:8000";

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
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || "Something went wrong. Please try again.");
  }
  return response.status === 204 ? null : response.json();
}

function DashboardApp() {
  const [token, setToken] = useState(() => localStorage.getItem("linkqaz_token") || "");
  const [creator, setCreator] = useState(null);
  const [mode, setMode] = useState("register");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [auth, setAuth] = useState({ email: "", password: "", username: "", display_name: "" });
  const [link, setLink] = useState({ title: "", url: "" });
  const [profileForm, setProfileForm] = useState({ display_name: "", bio: "" });
  const [analytics, setAnalytics] = useState(null);
  const [aiDescription, setAiDescription] = useState("");
  const [aiSuggestion, setAiSuggestion] = useState("");
  const [leads, setLeads] = useState([]);
  const [telegramChatId, setTelegramChatId] = useState("");
  const [telegramConfigured, setTelegramConfigured] = useState(false);

  useEffect(() => {
    if (!token) return;
    api("/api/v1/auth/me", {}, token)
      .then(setCreator)
      .catch(() => {
        localStorage.removeItem("linkqaz_token");
        setToken("");
      });
  }, [token]);

  useEffect(() => {
    if (!creator || !token) { setAnalytics(null); setLeads([]); return; }
    api(`/api/v1/creators/${creator.username}/analytics`, {}, token)
      .then(setAnalytics)
      .catch(() => setAnalytics(null));
    api(`/api/v1/creators/${creator.username}/leads`, {}, token)
      .then(setLeads)
      .catch(() => setLeads([]));
    api(`/api/v1/creators/${creator.username}/telegram`, {}, token)
      .then(result => setTelegramConfigured(result.configured))
      .catch(() => setTelegramConfigured(false));
  }, [creator?.id, creator?.username, token]);

  useEffect(() => {
    if (creator) {
      setProfileForm({ display_name: creator.display_name, bio: creator.bio || "" });
    }
  }, [creator?.id, creator?.display_name, creator?.bio]);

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
      localStorage.setItem("linkqaz_token", result.access_token);
      setToken(result.access_token);
      setNotice("You're signed in. Welcome to LinkQaz!");
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function saveTelegramSettings(event) {
    event.preventDefault(); setBusy(true); setError(""); setNotice("");
    try {
      await api(`/api/v1/creators/${creator.username}/telegram`, {
        method: "PUT", body: JSON.stringify({ chat_id: telegramChatId }),
      }, token);
      setTelegramConfigured(true); setTelegramChatId("");
      setNotice("Telegram notifications are configured for new leads.");
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function disableTelegramSettings() {
    setBusy(true); setError(""); setNotice("");
    try {
      await api(`/api/v1/creators/${creator.username}/telegram`, { method: "DELETE" }, token);
      setTelegramConfigured(false); setTelegramChatId("");
      setNotice("Telegram notifications have been disabled.");
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function generateBioSuggestion() {
    setBusy(true); setError(""); setNotice(""); setAiSuggestion("");
    try {
      const result = await api("/api/v1/creators/bio-suggestion", {
        method: "POST",
        body: JSON.stringify({ description: aiDescription }),
      }, token);
      setAiSuggestion(result.suggested_bio);
      setNotice("AI suggestion is ready. Review it before saving.");
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function saveProfile(event) {
    event.preventDefault();
    setBusy(true); setError(""); setNotice("");
    try {
      const updated = await api(`/api/v1/creators/${creator.username}`, {
        method: "PATCH",
        body: JSON.stringify(profileForm),
      }, token);
      setCreator(updated);
      setNotice("Profile updated successfully.");
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function addLink(event) {
    event.preventDefault();
    setBusy(true); setError(""); setNotice("");
    try {
      await api(`/api/v1/creators/${creator.username}/links`, {
        method: "POST",
        body: JSON.stringify({ ...link, position: creator.links.length }),
      }, token);
      const updated = await api("/api/v1/auth/me", {}, token);
      setCreator(updated);
      setLink({ title: "", url: "" });
      setNotice("Link added successfully.");
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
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

  async function moveLink(id, direction) {
    const current = [...creator.links];
    const index = current.findIndex(item => item.id === id);
    const target = index + direction;
    if (index < 0 || target < 0 || target >= current.length) return;
    [current[index], current[target]] = [current[target], current[index]];
    setBusy(true); setError(""); setNotice("");
    try {
      const updated = await api(`/api/v1/creators/${creator.username}/links/order`, {
        method: "PATCH",
        body: JSON.stringify({ link_ids: current.map(item => item.id) }),
      }, token);
      setCreator(updated);
      setNotice("Link order updated.");
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  async function removeLink(id) {
    setBusy(true); setError(""); setNotice("");
    try {
      await api(`/api/v1/links/${id}`, { method: "DELETE" }, token);
      setCreator(await api("/api/v1/auth/me", {}, token));
      setNotice("Link removed.");
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }

  function logout() {
    localStorage.removeItem("linkqaz_token");
    setToken(""); setCreator(null); setNotice("You have signed out.");
  }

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
          <form className="auth-card" onSubmit={submitAuth}>
            <div className="tabs">
              <button type="button" className={mode === "register" ? "tab active" : "tab"} onClick={() => setMode("register")}>Create account</button>
              <button type="button" className={mode === "login" ? "tab active" : "tab"} onClick={() => setMode("login")}>Sign in</button>
            </div>
            <h2>{mode === "register" ? "Join LinkQaz" : "Welcome back"}</h2>
            <p className="muted">{mode === "register" ? "Set up your creator profile in a minute." : "Sign in to manage your creator page."}</p>
            {mode === "register" && <>
              <label>Display name<input name="display_name" value={auth.display_name} onChange={updateAuth} placeholder="Your name" minLength="1" maxLength="100" required /></label>
              <label>Username<input name="username" value={auth.username} onChange={updateAuth} placeholder="yourname" pattern="[A-Za-z0-9_]{3,40}" required /></label>
            </>}
            <label>Email<input name="email" type="email" value={auth.email} onChange={updateAuth} placeholder="you@example.com" required /></label>
            <label>Password<input name="password" type="password" value={auth.password} onChange={updateAuth} placeholder="At least 8 characters" minLength="8" required /></label>
            <button className="cta full" disabled={busy}>{busy ? "Please wait..." : mode === "register" ? "Create my page ↗" : "Sign in ↗"}</button>
            <p className="fine-print">By continuing, you agree to use LinkQaz responsibly. Keep your password private.</p>
          </form>
        </section>
      ) : (
        <section className="dashboard">
          <div className="dashboard-heading">
            <div><p className="eyebrow">CREATOR DASHBOARD</p><h1>Hey, <span>{creator.display_name.split(" ")[0]}.</span></h1><p className="intro">Manage your public page and the links you share.</p></div>
            <div className={creator.is_published ? "status live" : "status"}>{creator.is_published ? "● Page is public" : "○ Draft page"}</div>
          </div>
          <div className="dashboard-grid">
            <section className="panel telegram-panel">
              <h2>Telegram notifications</h2>
              <p className="muted">Get a private Telegram message when someone sends you an inquiry.</p>
              <p className={telegramConfigured ? "telegram-status configured" : "telegram-status"}>{telegramConfigured ? "● Chat destination saved" : "○ Not configured"}</p>
              <form className="link-form" onSubmit={saveTelegramSettings}>
                <label>Telegram chat ID or @channel<input value={telegramChatId} onChange={e => setTelegramChatId(e.target.value)} placeholder="e.g. 123456789" minLength="5" maxLength="64" required /></label>
                <button className="cta" disabled={busy || telegramChatId.trim().length < 5}>Save Telegram destination</button>
              </form>
              {telegramConfigured && <button type="button" className="secondary-action" onClick={disableTelegramSettings} disabled={busy}>Disable notifications</button>}
              <p className="fine-print">The bot token is configured privately on the server. Your chat ID is not shown on your public profile.</p>
            </section>
            <section className="panel leads-panel">
              <div className="panel-title"><h2>Lead inbox</h2><span>{leads.length} messages</span></div>
              {leads.length === 0 ? <p className="muted">No inquiries yet. Messages from your public page will appear here.</p> : leads.map(item => (
                <article className="lead-item" key={item.id}>
                  <div className="lead-heading"><strong>{item.visitor_name}</strong><span>{new Date(item.created_at).toLocaleString()}</span></div>
                  <a href={`mailto:${item.visitor_email}`}>{item.visitor_email}</a>
                  <p>{item.message}</p>
                </article>
              ))}
            </section>
            <section className="panel analytics-panel">
              <h2>Page analytics</h2>
              <div className="analytics-total">
                <strong>{analytics ? analytics.total_clicks : "—"}</strong>
                <span>Total link clicks</span>
              </div>
              {!analytics ? <p className="muted">Analytics are loading or temporarily unavailable.</p> : analytics.links.length === 0 ? (
                <p className="muted">Add a link to start tracking visits.</p>
              ) : (
                <>
                  {analytics.top_link && <p className="analytics-highlight">Top link: <strong>{analytics.top_link.title}</strong> · {analytics.top_link.click_count} clicks</p>}
                  <div className="analytics-list">
                    {analytics.links.map(item => (
                      <div className="analytics-row" key={item.id}>
                        <span>{item.title}</span><strong>{item.click_count}</strong>
                      </div>
                    ))}
                  </div>
                </>
              )}
            </section>
            <section className="panel">
              <h2>Your page</h2>
              <p className="muted">Your public username is <strong>@{creator.username}</strong>.</p>
              {creator.is_published ? <a className="public-link" href={`/u/${creator.username}`} target="_blank" rel="noreferrer">View public profile ↗</a> : <button className="cta" onClick={publishPage} disabled={busy}>Publish page ↗</button>}
              <p className="fine-print">Public profile API: /api/v1/creators/{creator.username}</p>
            </section>
            <section className="panel">
              <h2>Edit your profile</h2>
              <form onSubmit={saveProfile} className="link-form">
                <label>Display name<input value={profileForm.display_name} onChange={e => setProfileForm({ ...profileForm, display_name: e.target.value })} minLength="1" maxLength="100" required /></label>
                <label>Bio<textarea value={profileForm.bio} onChange={e => setProfileForm({ ...profileForm, bio: e.target.value })} placeholder="Tell visitors a little about yourself" maxLength="500" rows="4" /></label>
                <div className="ai-bio-tools">
                  <p className="muted">Need inspiration? Describe your work and let AI draft a bio.</p>
                  <label>About you<textarea value={aiDescription} onChange={e => setAiDescription(e.target.value)} placeholder="What do you create? Who do you help? What topics do you cover?" maxLength="1000" rows="3" /></label>
                  <button type="button" className="secondary-action" onClick={generateBioSuggestion} disabled={busy || aiDescription.trim().length < 20}>Generate bio draft ✦</button>
                  {aiSuggestion && <div className="ai-preview"><span>AI DRAFT · NOT SAVED</span><p>{aiSuggestion}</p><button type="button" className="secondary-action" onClick={() => setProfileForm({ ...profileForm, bio: aiSuggestion })}>Use this draft</button></div>}
                </div>
                <button className="cta" disabled={busy}>Save profile</button>
              </form>
            </section>
            <section className="panel">
              <h2>Add a link</h2>
              <form onSubmit={addLink} className="link-form">
                <label>Link title<input value={link.title} onChange={e => setLink({ ...link, title: e.target.value })} placeholder="My portfolio" maxLength="80" required /></label>
                <label>Destination URL<input type="url" value={link.url} onChange={e => setLink({ ...link, url: e.target.value })} placeholder="https://example.com" required /></label>
                <button className="cta" disabled={busy}>Add link +</button>
              </form>
            </section>
            <section className="panel links-panel">
              <div className="panel-title"><h2>Your links</h2><span>{creator.links.length} links</span></div>
              {creator.links.length === 0 ? <p className="muted">No links yet. Add your first one above.</p> : creator.links.map(item => (
                <div className="managed-link" key={item.id}>
                  <div><strong>{item.title}</strong><a href={item.url} target="_blank" rel="noreferrer">{item.url}</a><small className="click-stat">{item.click_count || 0} clicks</small></div>
                  <div className="link-actions">
                    <button className="move-button" onClick={() => moveLink(item.id, -1)} disabled={busy || creator.links[0]?.id === item.id} aria-label={`Move ${item.title} up`}>↑</button>
                    <button className="move-button" onClick={() => moveLink(item.id, 1)} disabled={busy || creator.links[creator.links.length - 1]?.id === item.id} aria-label={`Move ${item.title} down`}>↓</button>
                    <button className="remove-button" onClick={() => removeLink(item.id)} disabled={busy} aria-label={`Remove ${item.title}`}>Remove</button>
                  </div>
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

function PublicProfilePage() {
  const username = decodeURIComponent(window.location.pathname.split("/")[2] || "");
  const [creator, setCreator] = useState(null);
  const [error, setError] = useState("");
  const [leadForm, setLeadForm] = useState({ visitor_name: "", visitor_email: "", message: "" });
  const [leadSending, setLeadSending] = useState(false);
  const [leadSent, setLeadSent] = useState(false);
  const [leadError, setLeadError] = useState("");
  useEffect(() => {
    if (!username) { setError("Profile not found."); return; }
    api(`/api/v1/creators/${encodeURIComponent(username)}`)
      .then(setCreator)
      .catch((err) => setError(err.message));
  }, []);
  async function submitLead(event) {
    event.preventDefault(); setLeadSending(true); setLeadError(""); setLeadSent(false);
    try {
      await api(`/api/v1/creators/${encodeURIComponent(username)}/leads`, {
        method: "POST", body: JSON.stringify(leadForm),
      });
      setLeadForm({ visitor_name: "", visitor_email: "", message: "" });
      setLeadSent(true);
    } catch (err) { setLeadError(err.message); }
    finally { setLeadSending(false); }
  }

  return (
    <main className="page public-page">
      <nav className="nav"><a className="brand" href="/"><span className="brand-mark">L</span> linkqaz</a><span className="nav-link">CREATOR PROFILE</span></nav>
      {error && <section className="public-card"><h1>Page unavailable</h1><p className="muted">{error}</p><a className="public-link" href="/">Create your own LinkQaz page ↗</a></section>}
      {!creator && !error && <p className="muted">Loading profile…</p>}
      {creator && <section className="public-card">
        <div className="public-avatar">{creator.display_name.slice(0,1).toUpperCase()}</div>
        <p className="eyebrow">@{creator.username}</p>
        <h1>{creator.display_name}</h1>
        <p className="intro public-bio">{creator.bio || "Welcome to my LinkQaz page."}</p>
        <div className="public-links">
          {creator.links.length === 0 ? <p className="muted">No links published yet.</p> : creator.links.map((item) => (
            <a className="public-link-card" key={item.id} href={`${API}/api/v1/links/${item.id}/redirect`} target="_blank" rel="noreferrer">
              <span>{item.title}</span><span>↗</span>
            </a>
          ))}
        </div>
        <section className="contact-card">
          <h2>Get in touch</h2>
          <p className="muted">Send a message directly to this creator.</p>
          <form onSubmit={submitLead} className="link-form">
            <label>Your name<input value={leadForm.visitor_name} onChange={e => setLeadForm({ ...leadForm, visitor_name: e.target.value })} maxLength="100" required /></label>
            <label>Email<input type="email" value={leadForm.visitor_email} onChange={e => setLeadForm({ ...leadForm, visitor_email: e.target.value })} maxLength="255" required /></label>
            <label>Message<textarea value={leadForm.message} onChange={e => setLeadForm({ ...leadForm, message: e.target.value })} minLength="10" maxLength="2000" rows="4" required /></label>
            <button className="cta full" disabled={leadSending}>{leadSending ? "Sending..." : "Send message ↗"}</button>
          </form>
          {leadSent && <p className="feedback success" role="status">Your message has been sent.</p>}
          {leadError && <p className="feedback error" role="alert">{leadError}</p>}
        </section>
        <p className="public-footnote">Made with LinkQaz · Kazakhstan</p>
      </section>}
      <footer>© {new Date().getFullYear()} LinkQaz</footer>
    </main>
  );
}

const isPublicProfile = /^\/u\/[^/]+\/?$/.test(window.location.pathname);
createRoot(document.getElementById("root")).render(isPublicProfile ? <PublicProfilePage /> : <DashboardApp />);

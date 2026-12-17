import React from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

function App() {
  return (
    <main className="page">
      <nav className="nav">
        <a className="brand" href="/" aria-label="LinkQaz home">
          <span className="brand-mark">L</span> linkqaz
        </a>
        <a className="nav-link" href="#features">Features</a>
      </nav>

      <section className="hero">
        <p className="eyebrow">MADE FOR KAZAKHSTAN'S CREATORS</p>
        <h1>Your world.<br /><span>One link.</span></h1>
        <p className="intro">
          Bring your content, projects, and community together in one simple
          creator page. Built for the next generation of creators in Kazakhstan.
        </p>
        <a className="cta" href="mailto:hello@linkqaz.kz">Get early access <span>↗</span></a>
        <div className="preview" aria-label="Example creator page preview">
          <div className="preview-top"><span></span><span></span><span></span></div>
          <div className="avatar">Q</div>
          <strong>@yourname</strong>
          <p>Creator · Kazakhstan</p>
          <div className="preview-link">My latest project <span>↗</span></div>
          <div className="preview-link">Follow on Instagram <span>↗</span></div>
          <div className="preview-link">Contact me <span>↗</span></div>
          <small>POWERED BY LINKQAZ</small>
        </div>
      </section>

      <section className="features" id="features">
        <article><span>01</span><h2>One creator page</h2><p>Share everything important through one memorable link.</p></article>
        <article><span>02</span><h2>Understand your audience</h2><p>See which links get attention and learn what works.</p></article>
        <article><span>03</span><h2>AI, with a local touch</h2><p>Get help writing a bio that sounds like you.</p></article>
      </section>
      <footer>© {new Date().getFullYear()} LinkQaz · Made in Kazakhstan</footer>
    </main>
  );
}

createRoot(document.getElementById("root")).render(<App />);

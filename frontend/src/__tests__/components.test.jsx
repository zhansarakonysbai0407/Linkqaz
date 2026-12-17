import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { DashboardApp, PublicProfile } from "../main.jsx";

const creator = {
  id: 101,
  username: "test_creator",
  display_name: "Test Creator",
  bio: "A creator bio for component tests.",
  is_published: true,
  links: [{ id: 501, title: "Portfolio", url: "https://example.com", position: 0 }],
};

function jsonResponse(body, status = 200) {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: async () => body,
  };
}

beforeEach(() => {
  vi.stubGlobal("fetch", vi.fn());
  localStorage.clear();
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("PublicProfile", () => {
  it("renders the creator profile and tracked public link", async () => {
    fetch.mockResolvedValueOnce(jsonResponse(creator));
    render(<PublicProfile username="test_creator" />);

    expect(screen.getByText("Loading creator page…")).toBeInTheDocument();
    expect(await screen.findByRole("heading", { name: "Test Creator" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Portfolio/ })).toHaveAttribute(
      "href",
      "http://localhost:8000/r/501",
    );
    expect(screen.getByRole("heading", { name: "Contact Test Creator" })).toBeInTheDocument();
  });

  it("submits a collaboration request and shows success feedback", async () => {
    fetch
      .mockResolvedValueOnce(jsonResponse(creator))
      .mockResolvedValueOnce(jsonResponse({ id: 601, status: "new" }, 201));
    render(<PublicProfile username="test_creator" />);

    await screen.findByRole("heading", { name: "Test Creator" });
    fireEvent.change(screen.getByLabelText("Your name"), { target: { value: "Aigerim" } });
    fireEvent.change(screen.getByLabelText("Email address"), { target: { value: "aigerim@example.com" } });
    fireEvent.change(screen.getByLabelText("How can we collaborate?"), {
      target: { value: "I would like to discuss a creator partnership." },
    });
    fireEvent.click(screen.getByRole("button", { name: /Send collaboration request/ }));

    expect(await screen.findByText("Message sent successfully.")).toBeInTheDocument();
    expect(fetch).toHaveBeenLastCalledWith(
      "http://localhost:8000/api/v1/creators/test_creator/leads",
      expect.objectContaining({ method: "POST" }),
    );
  });

  it("shows a useful unavailable state when the creator API returns an error", async () => {
    fetch.mockResolvedValueOnce(jsonResponse({ detail: "Creator page not found" }, 404));
    render(<PublicProfile username="missing_creator" />);

    expect(await screen.findByRole("heading", { name: "Page unavailable." })).toBeInTheDocument();
    expect(screen.getByText("Creator page not found")).toBeInTheDocument();
  });
});

describe("DashboardApp", () => {
  it("switches between registration and sign-in form states", () => {
    render(<DashboardApp />);

    expect(screen.getByLabelText("Display name")).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Join LinkQaz" })).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));

    expect(screen.queryByLabelText("Display name")).not.toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Welcome back" })).toBeInTheDocument();
    expect(screen.getByLabelText("Email")).toBeInTheDocument();
    expect(screen.getByLabelText("Password")).toBeInTheDocument();
  });

  it("shows an authentication error when sign-in is rejected", async () => {
    fetch.mockResolvedValueOnce(jsonResponse({ detail: "Incorrect email or password" }, 401));
    render(<DashboardApp />);

    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
    fireEvent.change(screen.getByLabelText("Email"), { target: { value: "wrong@example.com" } });
    fireEvent.change(screen.getByLabelText("Password"), { target: { value: "WrongPass123!" } });
    fireEvent.click(screen.getByRole("button", { name: "Sign in ↗" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Incorrect email or password");
    await waitFor(() => expect(fetch).toHaveBeenCalledTimes(1));
  });
});

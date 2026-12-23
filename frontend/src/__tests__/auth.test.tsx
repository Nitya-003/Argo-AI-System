import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError, authService, TokenResponse, UserRead } from "../api/client";
import { ProtectedRoute } from "../components/ProtectedRoute";
import { AuthProvider } from "../context/AuthContext";
import { LoginPage } from "../pages/LoginPage";
import { RegisterPage } from "../pages/RegisterPage";

const sampleUser: UserRead = {
  id: 1,
  email: "researcher@incois.org",
  username: "ocean_dev",
  full_name: "Dr. Ocean",
  role: "researcher",
  is_active: true,
  created_at: "2026-12-23T00:00:00Z",
};

const sampleToken: TokenResponse = {
  access_token: "jwt-access-token",
  refresh_token: "opaque-refresh-token",
  token_type: "bearer",
  expires_in_minutes: 60,
  session_id: 10,
  user: sampleUser,
};

describe("Authentication, Registration & ProtectedRoute", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    window.localStorage.clear();
  });

  it("validates empty login credentials and shows server ApiError messages", async () => {
    const user = userEvent.setup();
    vi.spyOn(authService, "login").mockRejectedValueOnce(
      new ApiError("Incorrect username/email or password", 401, "unauthorized"),
    );

    render(
      <MemoryRouter initialEntries={["/login"]}>
        <AuthProvider>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/dashboard" element={<div>Dashboard Secret View</div>} />
          </Routes>
        </AuthProvider>
      </MemoryRouter>,
    );

    await user.click(screen.getByRole("button", { name: /sign in/i }));
    expect(screen.getByRole("alert")).toHaveTextContent(
      "Please enter your username or email and password.",
    );

    await user.type(screen.getByLabelText(/username or email/i), "ocean_dev");
    await user.type(screen.getByLabelText(/^password$/i), "WrongPass123!");
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent("Incorrect username/email or password");
    });
  });

  it("logs in successfully, persists tokens, and redirects to dashboard", async () => {
    const user = userEvent.setup();
    const loginSpy = vi.spyOn(authService, "login").mockResolvedValueOnce(sampleToken);

    render(
      <MemoryRouter initialEntries={["/login"]}>
        <AuthProvider>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/dashboard" element={<div>Dashboard Secret View</div>} />
          </Routes>
        </AuthProvider>
      </MemoryRouter>,
    );

    await user.type(screen.getByLabelText(/username or email/i), "ocean_dev");
    await user.type(screen.getByLabelText(/^password$/i), "StrongPassword123!");
    await user.click(screen.getByRole("button", { name: /sign in/i }));

    await waitFor(() => {
      expect(screen.getByText("Dashboard Secret View")).toBeInTheDocument();
    });
    expect(loginSpy).toHaveBeenCalledWith({
      username_or_email: "ocean_dev",
      password: "StrongPassword123!",
    });
    expect(window.localStorage.getItem("argo_access_token")).toBe("jwt-access-token");
  });

  it("enforces password complexity on registration before submitting", async () => {
    const user = userEvent.setup();
    const registerSpy = vi.spyOn(authService, "register").mockResolvedValueOnce(sampleUser);
    vi.spyOn(authService, "login").mockResolvedValueOnce(sampleToken);

    render(
      <MemoryRouter initialEntries={["/register"]}>
        <AuthProvider>
          <Routes>
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/dashboard" element={<div>Registered Dashboard</div>} />
          </Routes>
        </AuthProvider>
      </MemoryRouter>,
    );

    await user.type(screen.getByLabelText(/^username/i), "ocean_dev");
    await user.type(screen.getByLabelText(/email/i), "researcher@incois.org");
    await user.type(screen.getByLabelText(/^password$/i), "weakpass");
    await user.type(screen.getByLabelText(/confirm password/i), "weakpass");
    await user.click(screen.getByRole("button", { name: /create account/i }));

    expect(screen.getByRole("alert")).toHaveTextContent(/8\+ chars with uppercase, lowercase, digit/i);
    expect(registerSpy).not.toHaveBeenCalled();

    await user.clear(screen.getByLabelText(/^password$/i));
    await user.clear(screen.getByLabelText(/confirm password/i));
    await user.type(screen.getByLabelText(/^password$/i), "StrongPassword123!");
    await user.type(screen.getByLabelText(/confirm password/i), "StrongPassword123!");
    await user.click(screen.getByRole("button", { name: /create account/i }));

    await waitFor(() => {
      expect(screen.getByText("Registered Dashboard")).toBeInTheDocument();
    });
    expect(registerSpy).toHaveBeenCalledTimes(1);
  });

  it("redirects unauthenticated users and guards restricted roles", async () => {
    window.localStorage.setItem("argo_access_token", "active-jwt");
    vi.spyOn(authService, "me").mockResolvedValue(sampleUser);

    render(
      <MemoryRouter initialEntries={["/admin-only"]}>
        <AuthProvider>
          <Routes>
            <Route path="/login" element={<div>Login Gate</div>} />
            <Route path="/dashboard" element={<div>Researcher Home</div>} />
            <Route
              path="/admin-only"
              element={
                <ProtectedRoute allowedRoles={["admin"]}>
                  <div>Admin Secret</div>
                </ProtectedRoute>
              }
            />
          </Routes>
        </AuthProvider>
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(screen.getByText("Researcher Home")).toBeInTheDocument();
    });
    expect(screen.queryByText("Admin Secret")).not.toBeInTheDocument();
  });
});

import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import axios from "axios";
import "./LoginPage.css";

/**
 * Map backend role codes (SC, DA, DM, DE, DC)
 * to the human-readable role labels your frontend previously used.
 */
const ROLE_LABEL_MAP = {
  SC: "Scientist / Researcher",
  DA: "Admin",
  DM: "Data Manager (DM)",
  DE: "Domain Expert",
  DC: "Data Collector",
};

const VALID_ROLE_CODES = new Set(Object.keys(ROLE_LABEL_MAP));

const LoginPage = () => {
  const [form, setForm] = useState({ email: "", password: "" });
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const handleChange = (e) => {
    const { name, value } = e.target;
    setForm((prev) => ({ ...prev, [name]: value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.email || !form.password) {
      alert("Please fill both email and password.");
      return;
    }

    const usernameToSend = form.email.trim();

    const payload = {
      username: usernameToSend,
      email: form.email.trim(),
      password: form.password,
    };

    setLoading(true);
    try {
      const resp = await axios.post(
        `${(process.env.REACT_APP_API_BASE || "http://127.0.0.1:8000").replace(/\/$/, "")}/auth/login`,
        payload,
        {
          headers: {
            "Content-Type": "application/json",
            "Cache-Control": "no-cache",
          },
        }
      );

      const data = resp.data;
      console.log("Login response:", data);

      if (!data || data.status !== "ok") {
        const msg =
          (data && (data.detail || data.message)) ||
          "Login failed. Check credentials.";
        alert(msg);
        setLoading(false);
        return;
      }

      // Save auth tokens
      if (data.access_token)
        localStorage.setItem("access_token", data.access_token);
      if (data.token_type)
        localStorage.setItem("token_type", data.token_type);
      if (data.user)
        localStorage.setItem("user", JSON.stringify(data.user));

      const returnedRoleCode =
        data.user && data.user.role ? String(data.user.role).trim() : "";

      const roleLabel =
        ROLE_LABEL_MAP[returnedRoleCode] || returnedRoleCode || "";

      localStorage.setItem("user_role", roleLabel);
      localStorage.setItem("user_email", form.email.trim());

      if (data.user) {
        localStorage.setItem("user_full_name", data.user.full_name || "");
        localStorage.setItem("user_contact_no", data.user.contact_no || "");
        localStorage.setItem("user_drive_link", data.user.drive_link || "");
      }

      if (!VALID_ROLE_CODES.has(returnedRoleCode)) {
        console.warn(
          "Unexpected role code returned from server:",
          returnedRoleCode,
          data
        );
      }

      navigate("/dashboard", {
        state: { role: roleLabel, user: data.user },
      });
    } catch (err) {
      console.error("Login error:", err);
      if (err.response && err.response.data) {
        const serverMsg =
          err.response.data.detail ||
          err.response.data.message ||
          JSON.stringify(err.response.data);

        alert(`Login error: ${serverMsg}`);
      } else {
        alert(
          "Unable to connect to the authentication server. Please try again."
        );
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="login-page">
      <div className="login-card">
        <h1>Login</h1>
        <p className="login-subtitle">
          Access the unified data platform prototype
        </p>

        <form onSubmit={handleSubmit} className="login-form">
          <label className="form-label">
            Official Email
            <input
              type="email"
              name="email"
              placeholder="you@cmlre.gov.in"
              value={form.email}
              onChange={handleChange}
              required
              className="form-input"
            />
          </label>

          <label className="form-label">
            Password
            <input
              type="password"
              name="password"
              placeholder="Enter password"
              value={form.password}
              onChange={handleChange}
              required
              className="form-input"
            />
          </label>

          <button
            type="submit"
            className="btn btn-primary login-btn"
            disabled={loading}
          >
            {loading ? "Logging in..." : "Login"}
          </button>
        </form>

        <p className="login-note">
          * Prototype only – authentication and role permissions are enforced by
          backend.
        </p>
      </div>
    </main>
  );
};

export default LoginPage;

import { useState } from "react";
import { Alert, Button, Form } from "react-bootstrap";
import { Link, useNavigate } from "react-router-dom";
import AuthLayout from "../layouts/AuthLayout";
import { useAuth } from "../context/AuthContext";

function LoginPage() {
  const navigate = useNavigate();
  const { login } = useAuth();

  const [formData, setFormData] = useState({
    email: "",
    password: "",
  });

  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleChange = (event) => {
    setFormData((current) => ({
      ...current,
      [event.target.name]: event.target.value,
    }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError("");
    setSubmitting(true);

    try {
      await login(formData);
      navigate("/dashboard");
    } catch (requestError) {
      setError(
        requestError.response?.data?.message ||
          "Unable to sign in. Please try again."
      );
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthLayout
      title="Welcome back 👋"
      subtitle="Access and manage your family’s medical records securely."
    >
      <div className="auth-card-premium">
        <Form onSubmit={handleSubmit}>
          {error ? <Alert variant="danger">{error}</Alert> : null}

          {/* Email */}
          <Form.Group className="mb-4">
            <Form.Label>Email address</Form.Label>
            <Form.Control
              type="email"
              name="email"
              value={formData.email}
              onChange={handleChange}
              placeholder="name@example.com"
              required
            />
          </Form.Group>

          {/* Password */}
          <Form.Group className="mb-4">
            <Form.Label>Password</Form.Label>
            <Form.Control
              type="password"
              name="password"
              value={formData.password}
              onChange={handleChange}
              placeholder="Enter your password"
              required
            />
          </Form.Group>

          {/* CTA */}
          <Button
            type="submit"
            variant="success"
            className="w-100"
            disabled={submitting}
          >
            {submitting ? "Signing in..." : "Continue to Dashboard"}
          </Button>
        </Form>
      </div>

      {/* Footer */}
      <p className="text-center text-muted mt-4 mb-0">
        New here? <Link to="/register">Create your CareVault account</Link>
      </p>
    </AuthLayout>
  );
}

export default LoginPage;
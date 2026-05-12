import { Container } from "react-bootstrap";

function AuthLayout({ title, subtitle, children }) {
  return (
    <div className="auth-shell">
      <Container className="py-5">
        <div className="row justify-content-center">
          <div className="col-lg-5 col-md-7">
            <div className="brand-panel mb-4 text-center">
              <span className="brand-badge">CareVault</span>
              <h1 className="mt-3">{title}</h1>
              <p className="text-muted mb-0">{subtitle}</p>
            </div>
            <div className="auth-card">{children}</div>
          </div>
        </div>
      </Container>
    </div>
  );
}

export default AuthLayout;

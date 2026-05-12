import { Container } from "react-bootstrap";
import AppNavbar from "../components/AppNavbar";

function ProtectedLayout({ title, subtitle, children, fluid = false }) {
  return (
    <div className="dashboard-shell">
      <AppNavbar />
      <Container className="py-4 py-md-5" fluid={fluid}>
        <div className="mb-4">
          <span className="brand-badge">CareVault</span>
          <h1 className="mt-3 mb-2">{title}</h1>
          <p className="text-muted mb-0">{subtitle}</p>
        </div>
        {children}
      </Container>
    </div>
  );
}

export default ProtectedLayout;

import { Container, Nav, Navbar } from "react-bootstrap";
import { NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

function AppNavbar() {
  const navigate = useNavigate();
  const { logout, user } = useAuth();

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  // return (
  //   <Navbar bg="white" expand="lg" className="border-bottom shadow-sm">
  //     <Container>
  //       <Navbar.Brand as={NavLink} to="/dashboard" className="fw-bold text-success">
  //         CareVault
  //       </Navbar.Brand>
  //       <Navbar.Toggle aria-controls="carevault-nav" />
  //       <Navbar.Collapse id="carevault-nav">
  //         <Nav className="me-auto">
  //           <Nav.Link as={NavLink} to="/dashboard">
  //             Dashboard
  //           </Nav.Link>
  //           <Nav.Link as={NavLink} to="/members">
  //             Members
  //           </Nav.Link>
  //           <Nav.Link as={NavLink} to="/uploads">
  //             Uploads
  //           </Nav.Link>
  //         </Nav>
  //         <div className="d-flex align-items-center gap-3">
  //           <span className="text-muted small">{user?.fullName}</span>
  //           <button type="button" className="btn btn-outline-dark btn-sm" onClick={handleLogout}>
  //             Logout
  //           </button>
  //         </div>
  //       </Navbar.Collapse>
  //     </Container>
  //   </Navbar>
  // );
return (
  <Navbar expand="lg" className="premium-navbar px-3">
    <Container>
      
      {/* BRAND */}
      <Navbar.Brand
        as={NavLink}
        to="/dashboard"
        className="brand-logo"
      >
        CareVault
      </Navbar.Brand>

      <Navbar.Toggle aria-controls="carevault-nav" />

      <Navbar.Collapse id="carevault-nav">
        
        {/* CENTER LINKS */}
        <Nav className="mx-auto nav-links">
          <Nav.Link as={NavLink} to="/dashboard">
            Dashboard
          </Nav.Link>
          <Nav.Link as={NavLink} to="/members">
            Members
          </Nav.Link>
          <Nav.Link as={NavLink} to="/uploads">
            Uploads
          </Nav.Link>
        </Nav>

        {/* RIGHT SIDE */}
        <div className="nav-user">
          <span className="user-name">
            {user?.fullName}
          </span>

          <button
            type="button"
            className="btn btn-outline-secondary btn-sm logout-btn"
            onClick={handleLogout}
          >
            Logout
          </button>
        </div>

      </Navbar.Collapse>
    </Container>
  </Navbar>
);
}

export default AppNavbar;

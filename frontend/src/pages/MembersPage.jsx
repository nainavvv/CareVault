import { useEffect, useState } from "react";
import {
  Alert,
  Button,
  Card,
  Col,
  Form,
  ListGroup,
  Row,
  Spinner,
} from "react-bootstrap";
import { useNavigate } from "react-router-dom";
import client from "../api/client";
import ProtectedLayout from "../layouts/ProtectedLayout";

const initialForm = {
  name: "",
  age: "",
  gender: "",
  relation: "",
  medicalNotes: "",
};

function MembersPage() {
  const navigate = useNavigate();
  const [members, setMembers] = useState([]);
  const [formData, setFormData] = useState(initialForm);
  const [editingId, setEditingId] = useState(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    loadMembers();
  }, []);

  const loadMembers = async () => {
    try {
      setLoading(true);
      const response = await client.get("/members");
      setMembers(response.data.data);
    } catch (requestError) {
      setError(
        requestError.response?.data?.message ||
          "Unable to load family members."
      );
    } finally {
      setLoading(false);
    }
  };

  const handleChange = (event) => {
    setFormData((current) => ({
      ...current,
      [event.target.name]: event.target.value,
    }));
  };

  const resetForm = () => {
    setFormData(initialForm);
    setEditingId(null);
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setError("");
    setSuccess("");
    setSubmitting(true);

    try {
      if (editingId) {
        const response = await client.put(
          `/members/${editingId}`,
          formData
        );
        setMembers((current) =>
          current.map((member) =>
            member.id === editingId ? response.data.data : member
          )
        );
        setSuccess("Member updated successfully.");
      } else {
        const response = await client.post("/members", formData);
        setMembers((current) => [response.data.data, ...current]);
        setSuccess("Member added successfully.");
      }

      resetForm();
    } catch (requestError) {
      setError(
        requestError.response?.data?.message ||
          "Unable to save member."
      );
    } finally {
      setSubmitting(false);
    }
  };

  const handleEdit = (member) => {
    setEditingId(member.id);
    setFormData({
      name: member.name || "",
      age: member.age ?? "",
      gender: member.gender || "",
      relation: member.relation || "",
      medicalNotes: member.medicalNotes || "",
    });
  };

  const handleDelete = async (memberId) => {
    try {
      await client.delete(`/members/${memberId}`);
      setMembers((current) =>
        current.filter((member) => member.id !== memberId)
      );
      if (editingId === memberId) resetForm();
    } catch (error) {
      setError("Unable to delete member.");
    }
  };

  return (
    <ProtectedLayout
      title="Family Members"
      subtitle="Manage profiles for your care network"
    >
      <div className="section">
        <Row className="g-4">
          {/* LEFT: FORM */}
          <Col lg={5}>
            <Card className="card-premium">
              <Card.Body>
                <div className="d-flex justify-content-between align-items-center mb-3">
                  <h3 className="section-title mb-0">
                    {editingId ? "Edit Member" : "Add Member"}
                  </h3>
                  {editingId && (
                    <Button
                      variant="outline-secondary"
                      size="sm"
                      onClick={resetForm}
                    >
                      Cancel
                    </Button>
                  )}
                </div>

                {error && <Alert variant="danger">{error}</Alert>}
                {success && <Alert variant="success">{success}</Alert>}

                <Form onSubmit={handleSubmit}>
                  <Form.Group className="mb-4">
                    <Form.Label>Name</Form.Label>
                    <Form.Control
                      name="name"
                      value={formData.name}
                      onChange={handleChange}
                      placeholder="Enter name"
                      required
                    />
                  </Form.Group>

                  <Row>
                    <Col sm={6}>
                      <Form.Group className="mb-4">
                        <Form.Label>Age</Form.Label>
                        <Form.Control
                          type="number"
                          name="age"
                          value={formData.age}
                          onChange={handleChange}
                        />
                      </Form.Group>
                    </Col>
                    <Col sm={6}>
                      <Form.Group className="mb-4">
                        <Form.Label>Gender</Form.Label>
                        <Form.Select
                          name="gender"
                          value={formData.gender}
                          onChange={handleChange}
                        >
                          <option value="">Select</option>
                          <option>Male</option>
                          <option>Female</option>
                          <option>Other</option>
                        </Form.Select>
                      </Form.Group>
                    </Col>
                  </Row>

                  <Form.Group className="mb-4">
                    <Form.Label>Relation</Form.Label>
                    <Form.Control
                      name="relation"
                      value={formData.relation}
                      onChange={handleChange}
                      placeholder="Father, Mother, etc."
                    />
                  </Form.Group>

                  <Form.Group className="mb-4">
                    <Form.Label>Medical Notes</Form.Label>
                    <Form.Control
                      as="textarea"
                      rows={3}
                      name="medicalNotes"
                      value={formData.medicalNotes}
                      onChange={handleChange}
                    />
                  </Form.Group>

                  <Button
                    type="submit"
                    variant="success"
                    className="w-100"
                    disabled={submitting}
                  >
                    {submitting
                      ? "Saving..."
                      : editingId
                      ? "Update Member"
                      : "Add Member"}
                  </Button>
                </Form>
              </Card.Body>
            </Card>
          </Col>

          {/* RIGHT: MEMBER LIST */}
          <Col lg={7}>
            <Card className="card-premium">
              <Card.Body>
                <div className="d-flex justify-content-between mb-3">
                  <h3 className="section-title">Your Members</h3>
                  <span className="text-muted small">
                    {members.length} profiles
                  </span>
                </div>

                {loading ? (
                  <div className="text-center py-5">
                    <Spinner animation="border" variant="success" />
                  </div>
                ) : members.length === 0 ? (
                  <div className="empty-state card-premium">
                    No members added yet
                  </div>
                ) : (
                  <ListGroup variant="flush">
                    {members.map((member) => (
                      <ListGroup.Item
                        key={member.id}
                        className="member-item"
                      >
                        <div className="d-flex justify-content-between align-items-center">
                          <div>
                            <button
                              type="button"
                              className="member-link-button fw-semibold"
                              onClick={() => navigate(`/members/${member.id}`)}
                            >
                              {member.name}
                            </button>

                            <div className="text-muted small mt-1">
                              {member.relation && <span>{member.relation}</span>}
                              {member.age && <span className="ms-2">• {member.age}</span>}
                              {member.gender && <span className="ms-2">• {member.gender}</span>}
                            </div>
                          </div>

                          <div className="d-flex gap-2">
                            <Button size="sm" className="btn-secondary-premium" onClick={() => handleEdit(member)}>
                              Edit
                            </Button>

                            <Button size="sm" className="btn-danger-premium" onClick={() => handleDelete(member.id)}>
                              Delete
                            </Button>
                          </div>
                        </div>
                      </ListGroup.Item>
                    ))}
                  </ListGroup>
                )}
              </Card.Body>
            </Card>
          </Col>
        </Row>
      </div>
    </ProtectedLayout>
  );
}

export default MembersPage;
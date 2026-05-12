import { useEffect, useState } from "react";
import { Alert, Button, Card, Col, Form, ListGroup, Row, Spinner } from "react-bootstrap";
import client from "../api/client";
import ProtectedLayout from "../layouts/ProtectedLayout";

function UploadPage() {
  const [members, setMembers] = useState([]);
  const [selectedMemberId, setSelectedMemberId] = useState("");
  const [title, setTitle] = useState("");
  const [documentType, setDocumentType] = useState("prescription");
  const [selectedFile, setSelectedFile] = useState(null);
  const [nextVisitDate, setNextVisitDate] = useState("");
  const [noNextVisit, setNoNextVisit] = useState(false);
  const [documents, setDocuments] = useState([]);
  const [membersLoading, setMembersLoading] = useState(true);
  const [documentsLoading, setDocumentsLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    loadMembers();
  }, []);

  useEffect(() => {
    if (selectedMemberId) {
      loadDocuments(selectedMemberId);
      return;
    }

    setDocuments([]);
  }, [selectedMemberId]);

  const loadMembers = async () => {
    try {
      setMembersLoading(true);
      const response = await client.get("/members");
      const loadedMembers = response.data.data;
      setMembers(loadedMembers);

      if (loadedMembers.length > 0) {
        setSelectedMemberId(String(loadedMembers[0].id));
      }
    } catch (requestError) {
      setError(requestError.response?.data?.message || "Unable to load family members.");
    } finally {
      setMembersLoading(false);
    }
  };

  const loadDocuments = async (memberId) => {
    try {
      setDocumentsLoading(true);
      setError("");
      const response = await client.get(`/documents/${memberId}`);
      setDocuments(response.data.data);
    } catch (requestError) {
      setError(requestError.response?.data?.message || "Unable to load documents.");
    } finally {
      setDocumentsLoading(false);
    }
  };

  const handleUpload = async (event) => {
    event.preventDefault();
    setError("");
    setSuccess("");

    if (!selectedMemberId) {
      setError("Please select a family member.");
      return;
    }

    if (!selectedFile) {
      setError("Please choose a file to upload.");
      return;
    }

    const formData = new FormData();
    formData.append("memberId", selectedMemberId);
    formData.append("title", title);
    formData.append("documentType", documentType);
    formData.append("file", selectedFile);
    formData.append("nextVisitDate", noNextVisit ? "" : nextVisitDate);
    formData.append("noNextVisit", String(noNextVisit));

    try {
      setUploading(true);
      const response = await client.post("/documents/upload", formData, {
        headers: {
          "Content-Type": "multipart/form-data",
        },
      });
      setDocuments((current) => [response.data.data, ...current]);
      setTitle("");
      setDocumentType("prescription");
      setSelectedFile(null);
      setNextVisitDate("");
      setNoNextVisit(false);
      event.target.reset();
      setSuccess("Document uploaded successfully.");
    } catch (requestError) {
      setError(requestError.response?.data?.message || "Unable to upload document.");
    } finally {
      setUploading(false);
    }
  };

  return (
    <ProtectedLayout
      title="Medical Document Uploads"
      subtitle="Upload reports and scans to the correct family member profile."
    >
      <Row className="g-4">
        <Col lg={5}>
          <Card className="card-premium">
            <Card.Body className="p-4">
              <div className="d-flex justify-content-between align-items-center mb-3">
                <h3 className="h5 mb-0">Upload Document</h3>
                <span className="brand-badge">New</span>
              </div>
              {error ? <Alert variant="danger">{error}</Alert> : null}
              {success ? <Alert variant="success">{success}</Alert> : null}

              <Form onSubmit={handleUpload}>
                <Form.Group className="mb-3">
                  <Form.Label>Select Family Member</Form.Label>
                  <Form.Select
                    className="premium-input"
                    value={selectedMemberId}
                    onChange={(event) => setSelectedMemberId(event.target.value)}
                    disabled={membersLoading || members.length === 0}
                  >
                    <option value="">Select member</option>
                    {members.map((member) => (
                      <option key={member.id} value={member.id}>
                        {member.name} {member.relation ? `(${member.relation})` : ""}
                      </option>
                    ))}
                  </Form.Select>
                </Form.Group>

                <Form.Group className="mb-3">
                  <Form.Label>Document Type</Form.Label>
                  <Form.Select
                    className="premium-input"
                    value={documentType}
                    onChange={(event) => setDocumentType(event.target.value)}
                  >
                    <option value="prescription">Prescription</option>
                    <option value="lab_report">Lab Report</option>
                  </Form.Select>
                </Form.Group>

                <Form.Group className="mb-3">
                  <Form.Label>Document Title</Form.Label>
                  <Form.Control
                    type="text"
                    placeholder="Optional custom title"
                    value={title}
                    onChange={(event) => setTitle(event.target.value)}
                    maxLength={255}
                  />
                  <Form.Text className="text-muted">
                    Leave blank to use the uploaded file name.
                  </Form.Text>
                </Form.Group>

                <Form.Group className="mb-3">
                  <Form.Label>Choose File</Form.Label>
                  <Form.Control
                    type="file"
                    accept=".pdf,.jpg,.jpeg,.png"
                    onChange={(event) => setSelectedFile(event.target.files?.[0] || null)}
                  />
                  <Form.Text className="text-muted">
                    Accepted: PDF, JPG, JPEG, PNG. Maximum size 10MB.
                  </Form.Text>
                </Form.Group>

                <Form.Group className="mb-3">
                  <Form.Label>Next Visit Date</Form.Label>
                  <Form.Control
                    type="date"
                    value={nextVisitDate}
                    onChange={(event) => setNextVisitDate(event.target.value)}
                    disabled={noNextVisit}
                  />
                </Form.Group>

                <Form.Group className="mb-4">
                  <Form.Check
                    type="checkbox"
                    label="No next visit"
                    checked={noNextVisit}
                    onChange={(event) => setNoNextVisit(event.target.checked)}
                  />
                </Form.Group>

                <Button type="submit" className="btn-premium w-100" disabled={uploading || members.length === 0}>
                  {uploading ? "Uploading..." : "Upload Document"}
                </Button>
              </Form>
            </Card.Body>
          </Card>
        </Col>

        <Col lg={7}>
          <Card className="card-premium">
            <Card.Body className="p-4">
              <div className="d-flex justify-content-between align-items-center mb-3">
                <h3 className="h5 mb-0">Uploaded Files</h3>
                <span className="text-muted small">{documents.length} file(s)</span>
              </div>

              {membersLoading || documentsLoading ? (
                <div className="d-flex justify-content-center py-5">
                  <Spinner animation="border" variant="success" />
                </div>
              ) : members.length === 0 ? (
                <div className="empty-state">
                  <h4 className="h6">No family members available</h4>
                  <p className="text-muted mb-0">
                    Add a family member first before uploading medical documents.
                  </p>
                </div>
              ) : documents.length === 0 ? (
                <div className="empty-state">
                  <h4 className="h6">No documents uploaded yet</h4>
                  <p className="text-muted mb-0">
                    Uploaded files for the selected member will appear here.
                  </p>
                </div>
              ) : (
                <ListGroup variant="flush">
                  {documents.map((document) => (
                    <ListGroup.Item key={document.id} className="px-0 py-3 border-0">
                      <div className="upload-item d-flex justify-content-between align-items-start">

                        <div>
                          <h4 className="h6 mb-1 fw-semibold">
                            {document.title || document.fileName}
                          </h4>

                          <div className="d-flex flex-wrap gap-2 align-items-center mt-1">
                            <span className="member-pill text-capitalize">
                              {(document.documentType || "prescription").replace("_", " ")}
                            </span>

                            <span className="member-pill">{document.fileType}</span>

                            <span className="text-muted small">
                              {document.filePath}
                            </span>
                          </div>
                        </div>

                        <span className="text-muted small text-end">
                          {formatDate(document.uploadedAt)}
                        </span>

                      </div>
                    </ListGroup.Item>
                  ))}
                </ListGroup>
              )}
            </Card.Body>
          </Card>
        </Col>
      </Row>
    </ProtectedLayout>
  );
}

function formatDate(value) {
  if (!value) {
    return "";
  }

  return new Date(value).toLocaleString();
}

export default UploadPage;

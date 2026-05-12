import { useEffect, useMemo, useState } from "react";
import { Accordion, Alert, Button, Card, Col, Form, Nav, Row, Spinner, Table } from "react-bootstrap";
import { Link, useParams } from "react-router-dom";
import client from "../api/client";
import ProtectedLayout from "../layouts/ProtectedLayout";

function MemberProfilePage() {
  const { memberId } = useParams();
  const [member, setMember] = useState(null);
  const [documents, setDocuments] = useState([]);
  const [memberSummary, setMemberSummary] = useState(null);
  const [reminders, setReminders] = useState(null);
  const [analyses, setAnalyses] = useState({});
  const [analysisLoading, setAnalysisLoading] = useState({});
  const [enhancing, setEnhancing] = useState({});
  const [savingMedicines, setSavingMedicines] = useState({});
  const [statusUpdating, setStatusUpdating] = useState({});
  const [editingMedicines, setEditingMedicines] = useState({});
  const [medicineDrafts, setMedicineDrafts] = useState({});
  const [activeTab, setActiveTab] = useState("prescription");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [notice, setNotice] = useState("");
  const [exporting, setExporting] = useState(false);

  useEffect(() => {
    loadRecords();
  }, [memberId]);

  const filteredDocuments = useMemo(
    () => documents.filter((document) => (document.documentType || "prescription") === activeTab),
    [documents, activeTab]
  );

  const prescriptionCount = useMemo(
    () => documents.filter((document) => (document.documentType || "prescription") === "prescription").length,
    [documents]
  );

  const labReportCount = useMemo(
    () => documents.filter((document) => (document.documentType || "prescription") === "lab_report").length,
    [documents]
  );

  const loadRecords = async () => {
    try {
      setLoading(true);
      setError("");
      const response = await client.get(`/members/${memberId}/records`);
      const [summaryResponse, remindersResponse] = await Promise.all([
        client.get(`/members/${memberId}/summary`),
        client.get(`/members/${memberId}/reminders`),
      ]);
      const loadedDocuments = response.data.data.documents;

      setMember(response.data.data.member);
      setDocuments(loadedDocuments);
      setMemberSummary(summaryResponse.data.data);
      setReminders(remindersResponse.data.data);
      await loadAnalyses(loadedDocuments);
    } catch (requestError) {
      setError(requestError.response?.data?.message || "Unable to load member records.");
    } finally {
      setLoading(false);
    }
  };

  const loadAnalyses = async (loadedDocuments) => {
    if (loadedDocuments.length === 0) {
      setAnalyses({});
      setAnalysisLoading({});
      return;
    }

    setAnalysisLoading(
      loadedDocuments.reduce((result, document) => ({ ...result, [document.id]: true }), {})
    );

    const results = await Promise.all(
      loadedDocuments.map(async (document) => {
        try {
          const response = await client.get(`/documents/${document.id}/analysis`);
          return [document.id, response.data.data];
        } catch (_error) {
          return [document.id, null];
        }
      })
    );

    setAnalyses(Object.fromEntries(results));
    setAnalysisLoading(
      loadedDocuments.reduce((result, document) => ({ ...result, [document.id]: false }), {})
    );
  };

  const handleDeleteDocument = async (documentId) => {
    try {
      setError("");
      setSuccess("");
      setNotice("");
      await client.delete(`/documents/${documentId}`);
      await loadRecords();
      setSuccess("Document deleted successfully.");
    } catch (requestError) {
      setError(requestError.response?.data?.message || "Unable to delete document.");
    }
  };

  const handleUpdateStatus = async (documentId, isActive) => {
    try {
      setError("");
      setSuccess("");
      setNotice("");
      setStatusUpdating((current) => ({ ...current, [documentId]: true }));
      await client.put(`/documents/${documentId}/status`, {
        is_active: isActive,
      });
      await loadRecords();
      setSuccess(isActive ? "Prescription marked as active." : "Prescription marked as completed.");
    } catch (requestError) {
      setError(requestError.response?.data?.message || "Unable to update prescription status.");
    } finally {
      setStatusUpdating((current) => ({ ...current, [documentId]: false }));
    }
  };

  const handleEnhanceWithAi = async (documentId) => {
    try {
      setError("");
      setSuccess("");
      setNotice("");
      setEnhancing((current) => ({ ...current, [documentId]: true }));
      const response = await client.post(`/documents/${documentId}/enhance-ai`);
      setAnalyses((current) => ({
        ...current,
        [documentId]: response.data.data,
      }));
      if (response.data.data?.methodUsed === "ai_vision") {
        setSuccess(response.data.message || "AI enhancement completed successfully.");
      } else {
        setNotice(response.data.message || "AI enhancement is currently unavailable. Showing OCR-based analysis instead.");
      }
    } catch (requestError) {
      setError(requestError.response?.data?.message || "Unable to enhance document.");
    } finally {
      setEnhancing((current) => ({ ...current, [documentId]: false }));
    }
  };

  const handleStartMedicineEdit = (documentId) => {
    setMedicineDrafts((current) => ({
      ...current,
      [documentId]: normalizeMedicinesForEdit(analyses[documentId]?.medicinesDetected),
    }));
    setEditingMedicines((current) => ({ ...current, [documentId]: true }));
  };

  const handleCancelMedicineEdit = (documentId) => {
    setEditingMedicines((current) => ({ ...current, [documentId]: false }));
    setMedicineDrafts((current) => {
      const next = { ...current };
      delete next[documentId];
      return next;
    });
  };

  const handleMedicineFieldChange = (documentId, index, field, value) => {
    setMedicineDrafts((current) => ({
      ...current,
      [documentId]: (current[documentId] || []).map((medicine, medicineIndex) =>
        medicineIndex === index ? { ...medicine, [field]: value } : medicine
      ),
    }));
  };

  const handleAddMedicineDraft = (documentId) => {
    setMedicineDrafts((current) => ({
      ...current,
      [documentId]: [
        ...(current[documentId] || []),
        {
          form: "unknown",
          medicine_name: "",
          strength: "",
          frequency: "",
          duration: "",
          confidence_score: 1,
          source_line: "user_confirmed",
        },
      ],
    }));
  };

  const handleRemoveMedicineDraft = (documentId, index) => {
    setMedicineDrafts((current) => ({
      ...current,
      [documentId]: (current[documentId] || []).filter((_, medicineIndex) => medicineIndex !== index),
    }));
  };

  const handleSaveMedicineEdits = async (documentId) => {
    try {
      setError("");
      setSuccess("");
      setNotice("");
      setSavingMedicines((current) => ({ ...current, [documentId]: true }));
      const response = await client.put(`/documents/${documentId}/analysis/medicines`, {
        medicines: medicineDrafts[documentId] || [],
      });
      setAnalyses((current) => ({
        ...current,
        [documentId]: response.data.data,
      }));
      await loadRecords();
      handleCancelMedicineEdit(documentId);
      setSuccess(response.data.message || "Medicines updated successfully.");
    } catch (requestError) {
      setError(requestError.response?.data?.message || "Unable to save medicine changes.");
    } finally {
      setSavingMedicines((current) => ({ ...current, [documentId]: false }));
    }
  };

  const handleOpenDocument = async (documentId, download = false) => {
    try {
      setError("");
      const response = await client.get(`/documents/view/${documentId}${download ? "?download=1" : ""}`, {
        responseType: "blob",
      });
      const objectUrl = window.URL.createObjectURL(response.data);

      if (download) {
        const link = document.createElement("a");
        link.href = objectUrl;
        link.download = getDownloadName(response.headers["content-disposition"]) || "document";
        document.body.appendChild(link);
        link.click();
        link.remove();
      } else {
        window.open(objectUrl, "_blank", "noopener,noreferrer");
      }

      window.setTimeout(() => window.URL.revokeObjectURL(objectUrl), 1000);
    } catch (requestError) {
      setError(requestError.response?.data?.message || "Unable to open document.");
    }
  };

  const handleExport = async () => {
    try {
      setError("");
      setExporting(true);
      const response = await client.get(`/members/${memberId}/export`, {
        responseType: "blob",
      });
      const objectUrl = window.URL.createObjectURL(response.data);
      const link = document.createElement("a");
      link.href = objectUrl;
      link.download = `carevault_member_${memberId}_records.xlsx`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.setTimeout(() => window.URL.revokeObjectURL(objectUrl), 1000);
    } catch (requestError) {
      setError(requestError.response?.data?.message || "Unable to export records.");
    } finally {
      setExporting(false);
    }
  };

  return (
  <ProtectedLayout
    title="Family Member Medical Records"
    subtitle="View member details, prescriptions, and lab insights"
  >
    {error && <Alert variant="danger">{error}</Alert>}
    {success && <Alert variant="success">{success}</Alert>}
    {notice && <Alert variant="warning">{notice}</Alert>}

    {loading ? (
      <div className="d-flex justify-content-center py-5">
        <Spinner animation="border" variant="success" />
      </div>
    ) : !member ? (
      <Card className="card-premium">
        <Card.Body className="p-4 text-muted">
          Member record could not be loaded.
        </Card.Body>
      </Card>
    ) : (
      <Row className="g-4">

        {/* LEFT SIDEBAR */}
        <Col xl={4}>
          <Card className="card-premium h-100 position-sticky" style={{ top: "100px" }}>
            <Card.Body className="p-4">

              <span className="brand-badge">Profile</span>

              <h2 className="h4 mt-3 fw-semibold">{member.name}</h2>

              <div className="d-flex flex-wrap gap-2 mt-2 mb-3">
                {member.relation && <span className="member-pill">{member.relation}</span>}
                {member.age && <span className="member-pill">{member.age} yrs</span>}
                {member.gender && <span className="member-pill">{member.gender}</span>}
              </div>

              <Button
                variant="success"
                size="sm"
                className="w-100 mb-2"
                onClick={handleExport}
                disabled={exporting}
              >
                {exporting ? "Exporting..." : "Export Records"}
              </Button>

              <Link to="/members" className="btn btn-outline-secondary btn-sm w-100 mb-4">
                Back to Members
              </Link>

              <div className="profile-stat d-flex justify-content-between">
                <span className="text-muted small">Age</span>
                <strong>{member.age ?? "-"}</strong>
              </div>

              <div className="profile-stat d-flex justify-content-between">
                <span className="text-muted small">Gender</span>
                <strong>{member.gender || "-"}</strong>
              </div>

              <div className="profile-stat">
                <span className="text-muted small">Notes</span>
                <p className="mb-0 mt-1">
                  {member.medicalNotes || "No notes available"}
                </p>
              </div>

            </Card.Body>
          </Card>
        </Col>

        {/* RIGHT CONTENT */}
        <Col xl={8}>

          {/* SUMMARY */}
          <Row className="g-3 mb-4">
            {[
              ["Reports", memberSummary?.total_reports],
              ["AI Enhanced", memberSummary?.total_ai_enhanced_reports],
              ["Medicines", memberSummary?.total_medicines_detected],
              ["Reminders", memberSummary?.total_upcoming_reminders],
            ].map(([label, value], i) => (
              <Col sm={6} xl={3} key={i}>
                <div className="summary-tile card-premium text-center">
                  <small className="text-muted">{label}</small>
                  <h4 className="mt-2 mb-0">{value ?? 0}</h4>
                </div>
              </Col>
            ))}
          </Row>

          {/* REMINDERS */}
          <Card className="card-premium mb-4">
            <Card.Body className="p-4">
              <h3 className="h5 mb-4">Reminders</h3>

              <Row className="g-3">

                <Col md={4}>
                  <Card className="chart-card h-100">
                    <Card.Body>
                      <h6>Upcoming Visits</h6>
                      {reminders?.upcoming_visits?.length ? (
                        <ul className="small ps-3">
                          {reminders.upcoming_visits.map((item) => (
                            <li key={item.documentId}>
                              {formatShortDate(item.nextVisitDate)} — {item.title}
                            </li>
                          ))}
                        </ul>
                      ) : <span className="text-muted small">No visits</span>}
                    </Card.Body>
                  </Card>
                </Col>

                <Col md={4}>
                  <Card className="chart-card h-100">
                    <Card.Body>
                      <h6>Tests</h6>
                      {reminders?.pending_tests?.length ? (
                        <ul className="small ps-3">
                          {reminders.pending_tests.map((t, i) => (
                            <li key={i}>{t.test}</li>
                          ))}
                        </ul>
                      ) : <span className="text-muted small">No tests</span>}
                    </Card.Body>
                  </Card>
                </Col>

                <Col md={4}>
                  <Card className="chart-card h-100">
                    <Card.Body>
                      <h6>Active Treatments</h6>
                      {reminders?.medicine_reminders?.length ? (
                        reminders.medicine_reminders.map((group) => (
                          <div key={group.documentId} className="mb-2">
                            <strong className="small">{group.title}</strong>
                            <ul className="small ps-3">
                              {group.medicines.map((m, i) => (
                                <li key={i}>
                                  <strong>{m.name}</strong>
                                  {m.frequency && ` — ${m.frequency}`}
                                  {m.duration && ` — ${m.duration}`}
                                </li>
                              ))}
                            </ul>
                          </div>
                        ))
                      ) : <span className="text-muted small">No treatments</span>}
                    </Card.Body>
                  </Card>
                </Col>

              </Row>
            </Card.Body>
          </Card>

          {/* HISTORY */}
          <Card className="card-premium">
            <Card.Body className="p-4">

              <div className="d-flex justify-content-between mb-3">
                <h3 className="h5">Medical History</h3>
                <span className="text-muted small">
                  {filteredDocuments.length} records
                </span>
              </div>

              <Nav
                variant="pills"
                activeKey={activeTab}
                onSelect={(v) => setActiveTab(v || "prescription")}
                className="mb-3 custom-tabs"
              >
                <Nav.Item>
                  <Nav.Link eventKey="prescription">
                    Prescriptions ({prescriptionCount})
                  </Nav.Link>
                </Nav.Item>
                <Nav.Item>
                  <Nav.Link eventKey="lab_report">
                    Lab Reports ({labReportCount})
                  </Nav.Link>
                </Nav.Item>
              </Nav>

              {filteredDocuments.length === 0 ? (
                <div className="empty-state card-premium">
                  No records available
                </div>
              ) : (
                <Accordion alwaysOpen>
                  {filteredDocuments.map((doc, index) => (
                    <Accordion.Item key={doc.id} eventKey={String(index)} className="card-premium mb-3">
                      <Accordion.Header>
                        <div>
                          <strong>{doc.title || doc.fileName}</strong>
                          <div className="small text-muted">
                            {getDocumentTypeLabel(doc.documentType)} • {doc.fileType}
                          </div>
                        </div>
                      </Accordion.Header>

                      <Accordion.Body>

                        <div className="d-flex flex-wrap gap-2 mb-3">
                          <Button size="sm" className="btn-secondary-premium" onClick={() => handleOpenDocument(doc.id)}>
                            View
                          </Button>

                          <Button size="sm" className="btn-secondary-premium" onClick={() => handleOpenDocument(doc.id, true)}>
                            Download
                          </Button>

                          {doc.documentType !== "lab_report" && (
                            <Button
                              size="sm"
                              className="btn-ghost"
                              onClick={() => handleUpdateStatus(doc.id, !doc.isActive)}
                            >
                              {doc.isActive ? "Mark Completed" : "Mark Active"}
                            </Button>
                          )}

                          <Button size="sm" className="btn-danger-premium" onClick={() => handleDeleteDocument(doc.id)}>
                            Delete
                          </Button>

                          <Button
                            size="sm"
                            className="btn-premium"
                            onClick={() => handleEnhanceWithAi(doc.id)}
                            disabled={Boolean(enhancing[doc.id])}
                          >
                            {enhancing[doc.id] ? "Enhancing..." : "Enhance AI"}
                          </Button>
                        </div>

                        {analysisLoading[doc.id] ? (
                          <p className="small text-muted">Processing...</p>
                        ) : analyses[doc.id] ? (
                          doc.documentType === "lab_report"
                            ? <LabReportAnalysis analysis={analyses[doc.id]} />
                            : <PrescriptionAnalysis
                                analysis={analyses[doc.id]}
                                documentId={doc.id}
                                isEditing={Boolean(editingMedicines[doc.id])}
                                draftMedicines={medicineDrafts[doc.id] || []}
                                isSaving={Boolean(savingMedicines[doc.id])}
                                onStartEdit={handleStartMedicineEdit}
                                onCancelEdit={handleCancelMedicineEdit}
                                onAddMedicine={handleAddMedicineDraft}
                                onRemoveMedicine={handleRemoveMedicineDraft}
                                onFieldChange={handleMedicineFieldChange}
                                onSaveMedicines={handleSaveMedicineEdits}
                              />
                        ) : (
                          <p className="small text-muted">No analysis available</p>
                        )}

                      </Accordion.Body>
                    </Accordion.Item>
                  ))}
                </Accordion>
              )}

            </Card.Body>
          </Card>

        </Col>
      </Row>
    )}
  </ProtectedLayout>
);
}

function PrescriptionAnalysis({
  analysis,
  documentId,
  isEditing,
  draftMedicines,
  isSaving,
  onStartEdit,
  onCancelEdit,
  onAddMedicine,
  onRemoveMedicine,
  onFieldChange,
  onSaveMedicines,
}) {
  return (
    <Row className="g-3">
      <Col xs={12}>
        <div className="d-flex align-items-center gap-2">
          <span className="text-muted small">Method</span>
          <span className={`badge ${getMethodBadgeClass(analysis.methodUsed)}`}>
            {getMethodLabel(analysis.methodUsed)}
          </span>
        </div>
      </Col>
      <Col xs={12}>
        <Card className="border-0 bg-light h-100">
          <Card.Body>
            <h4 className="h6 mb-2">Summary</h4>
            <p className="small text-muted mb-0">{analysis.summary || "No summary available."}</p>
          </Card.Body>
        </Card>
      </Col>
      <Col md={4}>
        <Card className="border-0 bg-light h-100">
          <Card.Body>
            <h4 className="h6 mb-2">Doctor Name</h4>
            <p className="small text-muted mb-0">{analysis.doctorName || "No doctor detected."}</p>
          </Card.Body>
        </Card>
      </Col>
      <Col md={4}>
        <Card className="border-0 bg-light h-100">
          <Card.Body>
            <h4 className="h6 mb-2">Disease</h4>
            <p className="small text-muted mb-0">{analysis.disease || "No disease inferred."}</p>
          </Card.Body>
        </Card>
      </Col>
      <Col md={4}>
        <Card className="border-0 bg-light h-100">
          <Card.Body>
            <h4 className="h6 mb-2">Next Visit</h4>
            <p className="small text-muted mb-0">
              {formatShortDate(analysis.nextVisitDate) || "No next visit set."}
            </p>
          </Card.Body>
        </Card>
      </Col>
      <Col md={6}>
        <Card className="border-0 bg-light h-100">
          <Card.Body>
            <div className="d-flex justify-content-between align-items-center mb-2 gap-2">
              <h4 className="h6 mb-0">Detected Medicines</h4>
              {isEditing ? (
                <div className="d-flex gap-2">
                  <Button
                    size="sm"
                    variant="outline-secondary"
                    onClick={() => onCancelEdit(documentId)}
                    disabled={isSaving}
                  >
                    Cancel
                  </Button>
                  <Button
                    size="sm"
                    variant="success"
                    onClick={() => onSaveMedicines(documentId)}
                    disabled={isSaving}
                  >
                    {isSaving ? "Saving..." : "Save Medicines"}
                  </Button>
                </div>
              ) : (
                <Button size="sm" variant="outline-success" onClick={() => onStartEdit(documentId)}>
                  Edit Medicines
                </Button>
              )}
            </div>
            {isEditing ? (
              <MedicineEditor
                medicines={draftMedicines}
                documentId={documentId}
                onAddMedicine={onAddMedicine}
                onRemoveMedicine={onRemoveMedicine}
                onFieldChange={onFieldChange}
              />
            ) : (
              renderMedicineCandidates(analysis.medicinesDetected)
            )}
          </Card.Body>
        </Card>
      </Col>
      <Col md={6}>
        <Card className="border-0 bg-light h-100">
          <Card.Body>
            <h4 className="h6 mb-2">Tests Recommended</h4>
            {renderList(analysis.testsRecommended)}
          </Card.Body>
        </Card>
      </Col>
      <Col md={6}>
        <Card className="border-0 bg-light h-100">
          <Card.Body>
            <h4 className="h6 mb-2">Risks</h4>
            {renderList(analysis.possibleRisks)}
          </Card.Body>
        </Card>
      </Col>
      <Col md={6}>
        <Card className="border-0 bg-light h-100">
          <Card.Body>
            <h4 className="h6 mb-2">Precautions</h4>
            {renderList(analysis.precautions)}
          </Card.Body>
        </Card>
      </Col>
    </Row>
  );
}

function LabReportAnalysis({ analysis }) {
  return (
    <Row className="g-3">
      <Col xs={12}>
        <div className="d-flex align-items-center gap-2">
          <span className="text-muted small">Method</span>
          <span className={`badge ${getMethodBadgeClass(analysis.methodUsed)}`}>
            {getMethodLabel(analysis.methodUsed)}
          </span>
        </div>
      </Col>
      <Col xs={12}>
        <Card className="border-0 bg-light h-100">
          <Card.Body>
            <h4 className="h6 mb-2">Summary</h4>
            <p className="small text-muted mb-0">{analysis.summary || "No summary available."}</p>
          </Card.Body>
        </Card>
      </Col>
      <Col md={6}>
        <Card className="border-0 bg-light h-100">
          <Card.Body>
            <h4 className="h6 mb-2">Abnormalities</h4>
            {renderList(analysis.possibleRisks)}
          </Card.Body>
        </Card>
      </Col>
      <Col md={6}>
        <Card className="border-0 bg-light h-100">
          <Card.Body>
            <h4 className="h6 mb-2">Recommendations</h4>
            {renderList(analysis.precautions)}
          </Card.Body>
        </Card>
      </Col>
    </Row>
  );
}

function MedicineEditor({ medicines, documentId, onAddMedicine, onRemoveMedicine, onFieldChange }) {
  return (
    <div className="d-flex flex-column gap-3">
      {(medicines || []).map((medicine, index) => (
        <Card key={`${documentId}-medicine-${index}`} className="border-0 shadow-sm">
          <Card.Body className="p-3">
            <Row className="g-2">
              <Col md={6}>
                <Form.Label className="small mb-1">Medicine Name</Form.Label>
                <Form.Control
                  size="sm"
                  value={medicine.medicine_name || ""}
                  onChange={(event) => onFieldChange(documentId, index, "medicine_name", event.target.value)}
                />
              </Col>
              <Col md={6}>
                <Form.Label className="small mb-1">Form</Form.Label>
                <Form.Control
                  size="sm"
                  value={medicine.form || ""}
                  onChange={(event) => onFieldChange(documentId, index, "form", event.target.value)}
                />
              </Col>
              <Col md={4}>
                <Form.Label className="small mb-1">Strength</Form.Label>
                <Form.Control
                  size="sm"
                  value={medicine.strength || ""}
                  onChange={(event) => onFieldChange(documentId, index, "strength", event.target.value)}
                />
              </Col>
              <Col md={4}>
                <Form.Label className="small mb-1">Frequency</Form.Label>
                <Form.Control
                  size="sm"
                  value={medicine.frequency || ""}
                  onChange={(event) => onFieldChange(documentId, index, "frequency", event.target.value)}
                />
              </Col>
              <Col md={4}>
                <Form.Label className="small mb-1">Duration</Form.Label>
                <Form.Control
                  size="sm"
                  value={medicine.duration || ""}
                  onChange={(event) => onFieldChange(documentId, index, "duration", event.target.value)}
                />
              </Col>
            </Row>
            <div className="d-flex justify-content-end mt-3">
              <Button size="sm" variant="outline-danger" onClick={() => onRemoveMedicine(documentId, index)}>
                Remove
              </Button>
            </div>
          </Card.Body>
        </Card>
      ))}

      <div>
        <Button size="sm" variant="outline-success" onClick={() => onAddMedicine(documentId)}>
          Add Medicine
        </Button>
      </div>
    </div>
  );
}

function formatDate(value) {
  if (!value) {
    return "";
  }

  return new Date(value).toLocaleString();
}

function formatShortDate(value) {
  if (!value) {
    return "";
  }

  return new Date(value).toLocaleDateString();
}

function getDownloadName(contentDisposition) {
  if (!contentDisposition) {
    return null;
  }

  const match = contentDisposition.match(/filename="?([^"]+)"?/i);
  return match ? match[1] : null;
}

// function renderList(items) {
//   if (!items || items.length === 0) {
//     return <p className="small text-muted mb-0">No analysis available.</p>;
//   }

//   return (
//     <ul className="small text-muted mb-0 ps-3">
//       {items.map((item, index) => (
//         <li key={`${item}-${index}`}>{item}</li>
//       ))}
//     </ul>
//   );
// }

function renderList(items) {
  if (!items || items.length === 0) {
    return <p className="small text-muted mb-0">No analysis available.</p>;
  }

  return (
    <ul className="small text-muted mb-0 ps-3">
      {items.map((item, index) => {
        if (typeof item === "object" && item !== null) {
          return (
            <li key={index}>
              <strong>{item.test_name || "Test"}</strong>: {item.observed_value}
              {item.reference_range ? ` (Ref: ${item.reference_range})` : ""}
              {" — "}
              <span
                style={{
                  color:
                    item.status === "High" || item.status === "Low"
                      ? "red"
                      : "green",
                }}
              >
                {item.status}
              </span>
            </li>
          );
        }

        return <li key={index}>{item}</li>;
      })}
    </ul>
  );
}

function renderMedicineCandidates(items) {
  if (!items || items.length === 0) {
    return <p className="small text-muted mb-0">No analysis available.</p>;
  }

  if (typeof items[0] === "string") {
    return renderList(items);
  }

  return (
    <div className="d-flex flex-column gap-2">
      {items.map((item, index) => (
        <div key={`${item.medicine_name || "candidate"}-${index}`} className="medicine-candidate">
          <div className="d-flex justify-content-between align-items-start gap-2">
            <div>
              <strong>{item.medicine_name || "Uncertain candidate"}</strong>
              <div className="small text-muted">
                {[item.form, item.strength, item.frequency, item.duration].filter(Boolean).join(" | ") ||
                  "Pattern-based candidate"}
              </div>
            </div>
            <span className="member-pill">Confidence {formatConfidence(item.confidence_score)}</span>
          </div>
        </div>
      ))}
    </div>
  );
}

function normalizeMedicinesForEdit(items) {
  if (!items || items.length === 0) {
    return [];
  }

  if (typeof items[0] === "string") {
    return items.map((item) => ({
      form: "unknown",
      medicine_name: item,
      strength: "",
      frequency: "",
      duration: "",
      confidence_score: 1,
      source_line: "user_confirmed",
    }));
  }

  return items.map((item) => ({
    form: item.form || "unknown",
    medicine_name: item.medicine_name || "",
    strength: item.strength || "",
    frequency: item.frequency || "",
    duration: item.duration || "",
    confidence_score: typeof item.confidence_score === "number" ? item.confidence_score : 1,
    source_line: item.source_line || "user_confirmed",
  }));
}

function formatConfidence(value) {
  if (typeof value !== "number") {
    return "0%";
  }

  return `${Math.round(value * 100)}%`;
}

function getMethodLabel(methodUsed) {
  if (methodUsed === "ai_vision") {
    return "AI Enhanced";
  }

  if (methodUsed === "rule_based") {
    return "Rule-Based";
  }

  return "Free OCR";
}

function getMethodBadgeClass(methodUsed) {
  if (methodUsed === "ai_vision") {
    return "bg-dark-subtle text-dark";
  }

  if (methodUsed === "rule_based") {
    return "bg-warning-subtle text-warning-emphasis";
  }

  return "bg-success-subtle text-success-emphasis";
}

function getDocumentTypeLabel(documentType) {
  return (documentType || "prescription") === "lab_report" ? "Lab Report" : "Prescription";
}

export default MemberProfilePage;

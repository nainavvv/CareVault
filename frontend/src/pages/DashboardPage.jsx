import { useEffect, useState } from "react";
import { Alert, Button, Card, Col, Row, Spinner, Table } from "react-bootstrap";
import { useNavigate } from "react-router-dom";
import { Cell, Legend, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import client from "../api/client";
import ProtectedLayout from "../layouts/ProtectedLayout";
import { useAuth } from "../context/AuthContext";

const PIE_COLORS = ["#198754", "#adb5bd", "#0d6efd", "#fd7e14", "#20c997", "#dc3545"];

function DashboardPage() {
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const [summary, setSummary] = useState(null);
  const [insights, setInsights] = useState(null);
  const [chartData, setChartData] = useState({
    statusDistribution: [],
    diseaseDistribution: [],
  });
  const [loading, setLoading] = useState(true);
  const [chartLoading, setChartLoading] = useState(true);
  const [insightsLoading, setInsightsLoading] = useState(false);
  const [error, setError] = useState("");
  const [chartError, setChartError] = useState("");
  const [insightsError, setInsightsError] = useState("");

  useEffect(() => {
    loadSummary();
    loadChartData();
  }, []);

  const loadSummary = async () => {
    try {
      setLoading(true);
      setError("");
      const response = await client.get("/dashboard/summary");
      setSummary(response.data.data);
    } catch (requestError) {
      setError(requestError.response?.data?.message || "Unable to load dashboard summary.");
    } finally {
      setLoading(false);
    }
  };

  const loadChartData = async () => {
    try {
      setChartLoading(true);
      setChartError("");

      const membersResponse = await client.get("/members");
      const members = membersResponse.data.data || [];

      if (members.length === 0) {
        setChartData({
          statusDistribution: [],
          diseaseDistribution: [],
        });
        return;
      }

      const recordsResponses = await Promise.all(
        members.map((member) => client.get(`/members/${member.id}/records`))
      );
      const documents = recordsResponses.flatMap((response) => response.data.data.documents || []);

      const activeCount = documents.filter((document) => document.isActive).length;
      const completedCount = documents.filter((document) => !document.isActive).length;

      const statusDistribution = [
        { name: "Active", value: activeCount },
        { name: "Completed", value: completedCount },
      ].filter((item) => item.value > 0);

      const uniqueDocumentIds = [...new Set(documents.map((document) => document.id))];
      const analysisResponses = await Promise.all(
        uniqueDocumentIds.map(async (documentId) => {
          try {
            const response = await client.get(`/documents/${documentId}/analysis`);
            return response.data.data;
          } catch (_error) {
            return null;
          }
        })
      );

      const diseaseCounts = {};
      analysisResponses.forEach((analysis) => {
        const diseaseString = analysis?.disease;

        if (!diseaseString) return;

        // Split multiple diseases (comma-separated)
        const diseases = diseaseString.split(",");

        diseases.forEach((disease) => {
          let clean = disease.trim();

          if (!clean) return;

          // Normalize (optional improvement)
          clean = clean.toLowerCase();

          // Capitalize nicely for UI
          const formatted =
            clean.charAt(0).toUpperCase() + clean.slice(1);

          diseaseCounts[formatted] = (diseaseCounts[formatted] || 0) + 1;
        });
      });

      const diseaseDistribution = Object.entries(diseaseCounts)
        .map(([name, value]) => ({ name, value }))
        .sort((left, right) => right.value - left.value);

      setChartData({
        statusDistribution,
        diseaseDistribution,
      });
    } catch (requestError) {
      setChartError(requestError.response?.data?.message || "Unable to load chart data.");
    } finally {
      setChartLoading(false);
    }
  };

  const loadFamilyInsights = async () => {
    try {
      setInsightsLoading(true);
      setInsightsError("");
      const response = await client.get("/dashboard/family-insights");
      setInsights(response.data.data);
    } catch (requestError) {
      setInsightsError(requestError.response?.data?.message || "Unable to generate family insights.");
    } finally {
      setInsightsLoading(false);
    }
  };

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  return (
    <ProtectedLayout
      title="CareVault Dashboard"
      subtitle="Track your family health activity, recent reports, and analysis coverage at a glance."
    >
      {error ? <Alert variant="danger">{error}</Alert> : null}

      <Card className="overview-card mb-4">
        <Card.Body className="p-4 p-md-5">
          <div className="overview-card mb-4">
          <div className="d-flex flex-column flex-md-row justify-content-between align-items-md-center gap-3 mb-4">
            <div>
              <span className="brand-badge">Overview</span>
              <h2 className="mt-3 mb-1">Welcome, {user?.fullName}</h2>
              <p className="text-muted mb-0">Your secure health record workspace is ready.</p>
            </div>
            <div className="d-flex flex-wrap gap-2 action-buttons">
              <div className="d-flex flex-wrap gap-2">
                <Button className="btn-premium" onClick={() => navigate("/members")}>
                  Add Member
                </Button>

                <Button className="btn-secondary-premium" onClick={() => navigate("/uploads")}>
                  Upload Report
                </Button>

                <Button className="btn-secondary-premium" onClick={() => navigate("/members")}>
                  View Members
                </Button>

                <Button className="btn-ghost" onClick={handleLogout}>
                  Logout
                </Button>
              </div>
            </div>
          </div>
          </div>
          {loading ? (
            <div className="d-flex justify-content-center py-5">
              <Spinner animation="border" variant="success" />
            </div>
          ) : (
            <>
              <Row className="g-3 mb-4">
                <Col md={6} xl={3}>
                  <div className="summary-tile">
                    <small className="text-uppercase text-muted">Family Members</small>
                    <h3 className="mt-2 mb-1">{summary?.total_family_members ?? 0}</h3>
                    <p className="mb-0 text-muted">Profiles under your account</p>
                  </div>
                </Col>
                <Col md={6} xl={3}>
                  <div className="summary-tile">
                    <small className="text-uppercase text-muted">Reports Uploaded</small>
                    <h3 className="mt-2 mb-1">{summary?.total_documents ?? 0}</h3>
                    <p className="mb-0 text-muted">Documents stored securely</p>
                  </div>
                </Col>
                <Col md={6} xl={3}>
                  <div className="summary-tile">
                    <small className="text-uppercase text-muted">AI Enhanced Reports</small>
                    <h3 className="mt-2 mb-1">{summary?.total_ai_enhanced_documents ?? 0}</h3>
                    <p className="mb-0 text-muted">Improved with vision analysis</p>
                  </div>
                </Col>
                <Col md={6} xl={3}>
                  <div className="summary-tile">
                    <small className="text-uppercase text-muted">Analysed Reports</small>
                    <h3 className="mt-2 mb-1">{summary?.total_reports_with_analysis ?? 0}</h3>
                    <p className="mb-0 text-muted">Reports with extraction available</p>
                  </div>
                </Col>
              </Row>

              <div className="section">
              <Card className="card-premium mb-4">
                <Card.Body>
                  <div className="d-flex justify-content-between align-items-center mb-3">
                    <h3 className="h5 mb-0">Health Analytics</h3>
                    <span className="text-muted small">Visual summary of your current records</span>
                  </div>

                  {chartError ? <Alert variant="danger">{chartError}</Alert> : null}

                  {chartLoading ? (
                    <div className="d-flex justify-content-center py-5">
                      <Spinner animation="border" variant="success" />
                    </div>
                  ) : (
                    <Row className="g-3">
                      <Col lg={6}>
                        <Card className="chart-card h-100">
                          <Card.Body>
                            <h4 className="h6 mb-3">Prescription Status</h4>
                            <ChartPanel
                              data={chartData.statusDistribution}
                              emptyMessage="No document status data available."
                            />
                          </Card.Body>
                        </Card>
                      </Col>
                      <Col lg={6}>
                        <Card className="chart-card h-100">
                          <Card.Body>
                            <h4 className="h6 mb-3">Disease Distribution</h4>
                            <ChartPanel
                              data={chartData.diseaseDistribution}
                              emptyMessage="No disease data available."
                            />
                          </Card.Body>
                        </Card>
                      </Col>
                    </Row>
                  )}
                </Card.Body>
              </Card>
              </div>
            <div className="section">
              <Card className="card-premium mb-4">
                <Card.Body>
                  <div className="d-flex flex-column flex-md-row justify-content-between align-items-md-center gap-3 mb-3">
                    <div>
                      <h3 className="h5 mb-1">Family Health Insights</h3>
                      <p className="text-muted mb-0">{getInsightsDisclaimer(insights)}</p>
                    </div>
                    <Button className="btn-premium" onClick={loadFamilyInsights} disabled={insightsLoading}>
                      {insightsLoading ? "Generating..." : "Generate Insights"}
                    </Button>
                  </div>

                  {insightsError ? <Alert variant="danger" className="mb-3">{insightsError}</Alert> : null}

                  {!insights ? (
                    <p className="text-muted mb-0">
                      Generate insights to review family-wide health patterns, recurring risks, and follow-up suggestions.
                    </p>
                  ) : !hasInsightContent(insights) ? (
                    <p className="text-muted mb-0">
                      No family insights are available yet. Upload and analyze more health records to see trends here.
                    </p>
                  ) : (
                    // <Row className="g-3">
                    //   <Col md={4}>
                    //     <Card className="border-0 h-100">
                    //       <Card.Body>
                    //         <h4 className="h6 mb-2">Patterns</h4>
                    //         {renderInsightList(insights.patterns)}
                    //       </Card.Body>
                    //     </Card>
                    //   </Col>
                    //   <Col md={4}>
                    //     <Card className="border-0 h-100">
                    //       <Card.Body>
                    //         <h4 className="h6 mb-2">Risks</h4>
                    //         {renderInsightList(insights.risks)}
                    //       </Card.Body>
                    //     </Card>
                    //   </Col>
                    //   <Col md={4}>
                    //     <Card className="border-0 h-100">
                    //       <Card.Body>
                    //         <h4 className="h6 mb-2">Suggestions</h4>
                    //         {renderInsightList(insights.suggestions)}
                    //       </Card.Body>
                    //     </Card>
                    //   </Col>
                    // </Row>
                  <div className="insight-grid">
                    <div className="insight-card">
                      <h4 className="insight-title">📌 Patterns</h4>
                      {renderInsightList(insights.patterns)}
                    </div>

                    <div className="insight-card">
                      <h4 className="insight-title">⚠ Risks</h4>
                      {renderInsightList(insights.risks)}
                    </div>

                    <div className="insight-card">
                      <h4 className="insight-title">💡 Suggestions</h4>
                      {renderInsightList(insights.suggestions)}
                    </div>
                  </div>
                  )}
                </Card.Body>
              </Card>
</div>
            <div className="section">
              <Card className="card-premium">
                <Card.Body>
                  <div className="d-flex justify-content-between align-items-center mb-3">
                    <h3 className="h5 mb-0">Recent Uploads</h3>
                    <span className="text-muted small">{summary?.recent_uploads?.length ?? 0} shown</span>
                  </div>

                  {!summary?.recent_uploads?.length ? (
                    <p className="text-muted mb-0">No recent uploads available yet.</p>
                  ) : (
                    <div className="table-responsive">
                      <Table hover className="align-middle mb-0 table-modern">
                        <thead>
                          <tr>
                            <th>Member</th>
                            <th>Prescription</th>
                            <th>Type</th>
                            <th>Method</th>
                            <th>Uploaded</th>
                          </tr>
                        </thead>
                        <tbody>
                          {summary.recent_uploads.map((upload) => (
                            <tr key={upload.id}>
                              <td>{upload.memberName}</td>
                              <td>{upload.title || upload.fileName}</td>
                              <td>{upload.fileType}</td>
                              <td>{upload.methodUsed === "ai_vision" ? "AI Enhanced" : "Free OCR"}</td>
                              <td>{formatDate(upload.uploadedAt)}</td>
                            </tr>
                          ))}
                        </tbody>
                      </Table>
                    </div>
                  )}
                </Card.Body>
              </Card>
              </div>
            </>
          )}
        </Card.Body>
      </Card>
    </ProtectedLayout>
  );
}

// function ChartPanel({ data, emptyMessage }) {
//   if (!data || data.length === 0) {
//     return (
//       <div className="d-flex align-items-center justify-content-center text-muted small" style={{ minHeight: 280 }}>
//         {emptyMessage}
//       </div>
//     );
//   }

//   return (
//     <div style={{ width: "100%", height: 280 }}>
//       <ResponsiveContainer>
//         <PieChart>
//           <Pie data={data} dataKey="value" nameKey="name" outerRadius={90} label>
//             {data.map((entry, index) => (
//               <Cell key={`${entry.name}-${index}`} fill={PIE_COLORS[index % PIE_COLORS.length]} />
//             ))}
//           </Pie>
//           <Tooltip />
//           <Legend />
//         </PieChart>
//       </ResponsiveContainer>
//     </div>
//   );
// }

function ChartPanel({ data, emptyMessage }) {
  if (!data || data.length === 0) {
    return (
      <div className="empty-chart">
        {emptyMessage}
      </div>
    );
  }

  return (
    <div className="chart-container">
      <ResponsiveContainer>
        <PieChart>
          <Pie
            data={data}
            dataKey="value"
            nameKey="name"
            outerRadius={90}
            innerRadius={45}   // 🔥 donut style
            paddingAngle={3}
          >
            {data.map((entry, index) => (
              <Cell
                key={`${entry.name}-${index}`}
                fill={PIE_COLORS[index % PIE_COLORS.length]}
              />
            ))}
          </Pie>
          <Tooltip />
          <Legend iconType="circle" />
        </PieChart>
      </ResponsiveContainer>
    </div>
  );
}

function renderInsightList(items) {
  if (!items || items.length === 0) {
    return <p className="text-muted small mb-0">No insight available.</p>;
  }

  return (
    <ul className="small text-muted mb-0 ps-3">
      {items.map((item, index) => (
        <li key={`${item}-${index}`}>{item}</li>
      ))}
    </ul>
  );
}

function hasInsightContent(insights) {
  return Boolean(
    (insights?.patterns && insights.patterns.length) ||
    (insights?.risks && insights.risks.length) ||
    (insights?.suggestions && insights.suggestions.length)
  );
}

function getInsightsDisclaimer(insights) {
  if (!insights) {
    return "Generate optional family insights from your existing records. These insights are not a medical diagnosis.";
  }

  if (insights.methodUsed === "ai_vision") {
    return "This is AI-generated insight and not a medical diagnosis.";
  }

  return "These are rule-based insights from your existing records and not a medical diagnosis.";
}

function formatDate(value) {
  if (!value) {
    return "";
  }

  return new Date(value).toLocaleString();
}

export default DashboardPage;

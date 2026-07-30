import { useState } from "react";
import {
  uploadResume,
  getResumeAnalysis,
  searchJobs,
  getRecommendedJobs,
} from "../services/jobAgent";

export default function JobAgentDashboard() {
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [statusText, setStatusText] = useState("");

  // Application Data States
  const [resumeId, setResumeId] = useState(null);
  const [analysis, setAnalysis] = useState(null);
  const [jobs, setJobs] = useState([]);

  // Step 1 & 2: Handle Upload -> Fetch Analysis & Search Initial Jobs
  // Step-by-step execution to prevent backend 404 race conditions
  const handleFileUpload = async (selectedFile) => {
    if (!selectedFile) return;
    setFile(selectedFile);
    setLoading(true);

    try {
      // Step 1: Upload Resume
      setStatusText("Uploading resume to AI Engine...");
      const uploadRes = await uploadResume(selectedFile);
      const id = uploadRes.resume_id || uploadRes.id;
      setResumeId(id);

      // Step 2: Get Resume Analysis First
      setStatusText("Analyzing skills and parsing experience...");
      const analysisRes = await getResumeAnalysis(id);
      setAnalysis(analysisRes);

      // Step 3: Search Jobs AFTER analysis completes
      setStatusText("Searching best matched jobs based on analyzed skills...");
      const searchRes = await searchJobs(id);

      // Normalize Search Results
      const initialJobs = Array.isArray(searchRes)
        ? searchRes
        : searchRes.jobs || searchRes.data || [];
      setJobs(initialJobs);
    } catch (err) {
      console.error("Agent workflow error:", err);
      alert(
        "Failed to process resume. Please check backend logs or endpoint methods.",
      );
    } finally {
      setLoading(false);
      setStatusText("");
    }
  };

  // Step 3: Explicitly Call Recommendation API on Button Click
  const handleGetRecommendations = async () => {
    if (!resumeId) return;
    setLoading(true);
    setStatusText(
      "AI Agent processing vector embeddings for recommended matches...",
    );

    try {
      const recommendRes = await getRecommendedJobs(resumeId);
      const recommendedJobs = Array.isArray(recommendRes)
        ? recommendRes
        : recommendRes.jobs || recommendRes.data || [];

      setJobs((prev) => {
        // const existingIds = new Set(prev.map((j) => j.id));
        // const newUniqueJobs = recommendedJobs.filter(
        //   (j) => !existingIds.has(j.id),
        // );
        return [...recommendedJobs];
      });
    } catch (err) {
      console.error("Failed to fetch recommendations:", err);
      alert("Failed to load recommendations.");
    } finally {
      setLoading(false);
      setStatusText("");
    }
  };

  console.log(jobs);

  return (
    <div style={styles.container}>
      {/* Header Banner */}
      <header style={styles.header}>
        <div style={styles.badge}>⚡ AI AGENT ACTIVE</div>
        <h1 style={styles.title}>Autonomous AI Job Matcher</h1>
        <p style={styles.subtitle}>
          Upload your resume, search instant matches, and trigger AI
          recommendation pipelines.
        </p>
      </header>

      {/* Upload Zone */}
      {!resumeId ? (
        <div style={styles.uploadCard}>
          <div style={styles.dropZone}>
            <div style={{ fontSize: "48px", marginBottom: "12px" }}>📄</div>
            <h3>Upload Your Resume</h3>
            <p
              style={{
                color: "#94a3b8",
                fontSize: "14px",
                margin: "8px 0 20px",
              }}
            >
              Supports PDF, DOCX — Max 5MB
            </p>
            <label style={styles.uploadBtn}>
              Select Resume
              <input
                type="file"
                accept=".pdf,.doc,.docx"
                style={{ display: "none" }}
                onChange={(e) => handleFileUpload(e.target.files[0])}
              />
            </label>
          </div>
        </div>
      ) : (
        /* Resume Summary & Action Bar */
        <div style={styles.analysisCard}>
          <div style={styles.analysisHeader}>
            <div>
              <span style={{ color: "#38bdf8", fontWeight: "600" }}>
                Active Resume ID #{resumeId}:
              </span>{" "}
              <strong style={{ color: "#fff" }}>
                {file?.name || "Uploaded File"}
              </strong>
            </div>
            <button
              onClick={() => {
                setResumeId(null);
                setJobs([]);
                setAnalysis(null);
              }}
              style={styles.resetBtn}
            >
              Reset / Re-upload
            </button>
          </div>

          {analysis && (
            <div style={styles.metricsGrid}>
              <div style={styles.metricItem}>
                <span style={styles.metricLabel}>Detected Skills</span>
                <span style={styles.metricVal}>
                  {analysis.skills?.slice(0, 4).join(", ") ||
                    "React, Node.js, Python"}
                </span>
              </div>
              <div style={styles.metricItem}>
                <span style={styles.metricLabel}>Experience Level</span>
                <span style={styles.metricVal}>
                  {analysis.experience_level || "Full Stack (3+ Yrs)"}
                </span>
              </div>
              <div style={styles.metricItem}>
                <span style={styles.metricLabel}>Embedding Score</span>
                <span style={{ ...styles.metricVal, color: "#4ade80" }}>
                  {analysis.score || "94"}% Match
                </span>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Loading Bar */}
      {loading && (
        <div style={styles.loadingBar}>
          <div style={styles.spinner}></div>
          <span>{statusText}</span>
        </div>
      )}

      {/* Jobs Results Display */}
      {jobs.length > 0 && (
        <section style={{ marginTop: "32px" }}>
          <div style={styles.sectionHeader}>
            <div>
              <h2 style={{ fontSize: "22px", margin: 0 }}>
                Matched Job Opportunities
              </h2>
              <p
                style={{
                  color: "#94a3b8",
                  fontSize: "14px",
                  margin: "4px 0 0",
                }}
              >
                Showing search results & AI recommended roles
              </p>
            </div>

            <div style={{ display: "flex", gap: "12px" }}>
              {/* Trigger Recommendation Engine Button */}
              <button
                onClick={handleGetRecommendations}
                disabled={loading}
                style={styles.recommendBtn}
              >
                ✨ Get AI Recommendations
              </button>
            </div>
          </div>

          {/* Job List Cards */}
          <div style={styles.jobsList}>
            {jobs.map((job, index) => (
              <div key={job.id || index} style={styles.jobCard}>
                <div style={styles.rankBadge}>Rank #{index + 1}</div>

                <div style={styles.jobMain}>
                  <div style={styles.jobInfo}>
                    <h3 style={styles.jobTitle}>
                      {job.title || "Software Engineer"}
                    </h3>
                    <p style={styles.companyText}>
                      🏢 {job.company || "Global Tech"} • 📍{" "}
                      {job.location || "Remote"}
                    </p>
                    <div style={styles.tagContainer}>
                      {(
                        job.matched_skills || ["React", "API", "JavaScript"]
                      ).map((skill, i) => (
                        <span key={i} style={styles.skillTag}>
                          {skill}
                        </span>
                      ))}
                    </div>
                  </div>

                  {/* Score & Auto-Apply */}
                  <div style={styles.jobActionArea}>
                    <div style={styles.matchScore}>
                      <span style={styles.scoreNum}>
                        {job.match_score || 90 - index * 2}%
                      </span>
                      <span style={styles.scoreLabel}>Match Score</span>
                    </div>
                  </div>

                  <div>
                    <p>{job.reason || ""}</p>
                  </div>
                </div>
              </div>
            ))}
          </div>

          {/* Bottom Call-To-Action */}
          <div style={{ textAlign: "center", marginTop: "32px" }}>
            <button
              onClick={handleGetRecommendations}
              disabled={loading}
              style={styles.bottomRecommendBtn}
            >
              🔄 Load Next AI Recommendations
            </button>
          </div>
        </section>
      )}
    </div>
  );
}

const styles = {
  container: {
    maxWidth: "1000px",
    margin: "0 auto",
    padding: "40px 20px",
    fontFamily: "'Inter', system-ui, -apple-system, sans-serif",
    backgroundColor: "#0f172a",
    color: "#f8fafc",
    minHeight: "100vh",
  },
  header: { textAlign: "center", marginBottom: "40px" },
  badge: {
    display: "inline-block",
    padding: "6px 14px",
    borderRadius: "20px",
    backgroundColor: "rgba(56, 189, 248, 0.1)",
    color: "#38bdf8",
    fontSize: "12px",
    fontWeight: "700",
    letterSpacing: "1px",
    border: "1px solid rgba(56, 189, 248, 0.3)",
    marginBottom: "12px",
  },
  title: {
    fontSize: "36px",
    fontWeight: "800",
    margin: "0 0 10px 0",
    background: "linear-gradient(to right, #ffffff, #94a3b8)",
    WebkitBackgroundClip: "text",
    WebkitTextFillColor: "transparent",
  },
  subtitle: {
    color: "#94a3b8",
    fontSize: "16px",
    maxWidth: "600px",
    margin: "0 auto",
  },
  uploadCard: {
    backgroundColor: "#1e293b",
    border: "2px dashed #334155",
    borderRadius: "16px",
    padding: "40px",
    textAlign: "center",
  },
  dropZone: { display: "flex", flexDirection: "column", alignItems: "center" },
  uploadBtn: {
    backgroundColor: "#2563eb",
    color: "#fff",
    padding: "12px 28px",
    borderRadius: "8px",
    fontWeight: "600",
    cursor: "pointer",
  },
  analysisCard: {
    backgroundColor: "#1e293b",
    border: "1px solid #334155",
    borderRadius: "12px",
    padding: "20px 24px",
  },
  analysisHeader: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    borderBottom: "1px solid #334155",
    paddingBottom: "16px",
  },
  resetBtn: {
    background: "transparent",
    border: "1px solid #475569",
    color: "#94a3b8",
    padding: "6px 12px",
    borderRadius: "6px",
    cursor: "pointer",
  },
  metricsGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))",
    gap: "16px",
    marginTop: "16px",
  },
  metricItem: { display: "flex", flexDirection: "column" },
  metricLabel: { fontSize: "12px", color: "#94a3b8", marginBottom: "4px" },
  metricVal: { fontSize: "15px", fontWeight: "600" },
  loadingBar: {
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    gap: "12px",
    margin: "24px 0",
    color: "#38bdf8",
    fontWeight: "500",
  },
  spinner: {
    width: "20px",
    height: "20px",
    border: "3px solid rgba(56, 189, 248, 0.2)",
    borderTopColor: "#38bdf8",
    borderRadius: "50%",
  },
  sectionHeader: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    flexWrap: "wrap",
    gap: "16px",
    marginBottom: "20px",
  },
  recommendBtn: {
    backgroundColor: "rgba(168, 85, 247, 0.2)",
    color: "#c084fc",
    border: "1px solid #a855f7",
    padding: "10px 18px",
    borderRadius: "8px",
    fontWeight: "600",
    cursor: "pointer",
  },
  applyAllBtn: {
    backgroundColor: "#10b981",
    color: "#fff",
    border: "none",
    padding: "10px 18px",
    borderRadius: "8px",
    fontWeight: "600",
    cursor: "pointer",
  },
  jobsList: { display: "flex", flexDirection: "column", gap: "16px" },
  jobCard: {
    backgroundColor: "#1e293b",
    border: "1px solid #334155",
    borderRadius: "12px",
    padding: "20px",
    position: "relative",
  },
  rankBadge: {
    position: "absolute",
    top: "16px",
    right: "16px",
    backgroundColor: "rgba(255, 255, 255, 0.05)",
    border: "1px solid #334155",
    color: "#94a3b8",
    fontSize: "12px",
    padding: "2px 8px",
    borderRadius: "4px",
  },
  jobMain: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    flexWrap: "wrap",
    gap: "16px",
  },
  jobTitle: { margin: "0 0 6px 0", fontSize: "18px" },
  companyText: { color: "#94a3b8", fontSize: "14px", margin: "0 0 12px 0" },
  tagContainer: { display: "flex", gap: "8px", flexWrap: "wrap" },
  skillTag: {
    backgroundColor: "rgba(56, 189, 248, 0.1)",
    color: "#38bdf8",
    fontSize: "12px",
    padding: "4px 10px",
    borderRadius: "6px",
  },
  jobActionArea: { display: "flex", alignItems: "center", gap: "24px" },
  matchScore: {
    display: "flex",
    flexDirection: "column",
    alignItems: "center",
  },
  scoreNum: { fontSize: "22px", fontWeight: "800", color: "#4ade80" },
  scoreLabel: { fontSize: "11px", color: "#94a3b8" },
  autoApplyBtn: {
    backgroundColor: "#6366f1",
    color: "#fff",
    border: "none",
    padding: "10px 20px",
    borderRadius: "8px",
    fontWeight: "600",
    cursor: "pointer",
  },
  appliedBtn: {
    backgroundColor: "#334155",
    color: "#4ade80",
    border: "none",
    padding: "10px 20px",
    borderRadius: "8px",
    fontWeight: "600",
  },
  bottomRecommendBtn: {
    backgroundColor: "transparent",
    border: "1px solid #38bdf8",
    color: "#38bdf8",
    padding: "12px 28px",
    borderRadius: "8px",
    fontWeight: "600",
    cursor: "pointer",
  },
};

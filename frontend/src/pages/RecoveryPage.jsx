import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  AlertCircle,
  Bot,
  CalendarCheck,
  CheckCircle2,
  Cpu,
  Loader2,
  MapPin,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  UserCheck,
} from "lucide-react";
import { apiService } from "../services/api";

const STAGE_LABELS = {
  evidence_collected: "Evidence Collected",
  questions_generated: "Verification Pending",
  answers_submitted: "Answers Submitted",
  verified_recommended: "Recommended Verified",
  manual_review_required: "Manual Admin Review",
  verification_rejected: "Verification Insufficient",
  recovery_scheduled: "Recovery Scheduled",
  recovered: "Recovered",
};

export function RecoveryPage() {
  const { sessionId } = useParams();
  const navigate = useNavigate();

  const [sessions, setSessions] = useState([]);
  const [activeSession, setActiveSession] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [answerMap, setAnswerMap] = useState({});
  const [submittingAnswers, setSubmittingAnswers] = useState(false);

  const [adminNotes, setAdminNotes] = useState("");
  const [reviewing, setReviewing] = useState(false);

  const [pickupLocation, setPickupLocation] = useState("");
  const [pickupTime, setPickupTime] = useState("");
  const [instructions, setInstructions] = useState("");
  const [markRecovered, setMarkRecovered] = useState(false);
  const [coordinating, setCoordinating] = useState(false);

  const loadWorkflowData = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const listRes = await apiService.listVerificationSessions();
      const allSessions = listRes.sessions || [];
      setSessions(allSessions);

      let chosen = null;
      if (sessionId) {
        chosen = await apiService.getVerificationSession(sessionId);
      } else if (allSessions.length > 0) {
        chosen = allSessions[0];
      }

      setActiveSession(chosen);
      if (chosen) {
        const prefilled = {};
        (chosen.submitted_answers || []).forEach((a) => {
          prefilled[a.question_id] = a.answer;
        });
        setAnswerMap(prefilled);
        if (chosen.recovery_details?.pickup_location) {
          setPickupLocation(chosen.recovery_details.pickup_location);
          setPickupTime(chosen.recovery_details.pickup_time || "");
          setInstructions(chosen.recovery_details.instructions || "");
          setMarkRecovered(Boolean(chosen.recovery_details.completed));
        }
      }
    } catch (err) {
      setError(err.message || "Unable to load multi-agent recovery sessions.");
    } finally {
      setLoading(false);
    }
  }, [sessionId]);

  useEffect(() => {
    loadWorkflowData();
  }, [loadWorkflowData]);

  async function handleSubmitAnswers(event) {
    event.preventDefault();
    if (!activeSession) return;

    const payload = activeSession.questions.map((q) => ({
      question_id: q.question_id,
      answer: (answerMap[q.question_id] || "").trim(),
    }));

    if (payload.some((entry) => !entry.answer)) {
      setError("Please answer all verification questions before submitting.");
      return;
    }

    setSubmittingAnswers(true);
    setError("");
    try {
      const updated = await apiService.submitVerificationAnswers(activeSession.id, payload);
      setActiveSession(updated);
      setSessions((prev) => prev.map((s) => (s.id === updated.id ? updated : s)));
    } catch (err) {
      setError(err.message || "Failed to evaluate verification answers.");
    } finally {
      setSubmittingAnswers(false);
    }
  }

  async function handleAdminReview(decision) {
    if (!activeSession) return;
    setReviewing(true);
    setError("");
    try {
      const updated = await apiService.adminReviewSession(activeSession.id, decision, adminNotes);
      setActiveSession(updated);
      setSessions((prev) => prev.map((s) => (s.id === updated.id ? updated : s)));
    } catch (err) {
      setError(err.message || "Failed to record admin review decision.");
    } finally {
      setReviewing(false);
    }
  }

  async function handleCoordinateRecovery(event) {
    event.preventDefault();
    if (!activeSession) return;
    setCoordinating(true);
    setError("");
    try {
      const updated = await apiService.coordinateRecovery(activeSession.id, {
        pickup_location: pickupLocation,
        pickup_time: pickupTime,
        instructions,
        mark_recovered: markRecovered,
      });
      setActiveSession(updated);
      setSessions((prev) => prev.map((s) => (s.id === updated.id ? updated : s)));
    } catch (err) {
      setError(err.message || "Failed to coordinate item recovery.");
    } finally {
      setCoordinating(false);
    }
  }

  const canScheduleRecovery =
    activeSession &&
    ["verified_recommended", "recovery_scheduled", "recovered"].includes(
      activeSession.workflow_stage
    );

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-violet-500/10 border border-violet-500/30 px-3 py-1 text-xs font-semibold text-violet-300">
            <Bot className="w-3.5 h-3.5" />
            Part 3 Multi-Agent Recovery &amp; Verification
          </span>
          <h1 className="mt-2 text-3xl font-bold font-display text-white">
            Multi-Agent Verification Console
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Coordinated evidence analysis, confidential ownership verification, manual admin
            oversight, and handover scheduling.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {sessions.length > 0 && (
            <select
              value={activeSession?.id || ""}
              onChange={(e) => navigate(`/recovery/${encodeURIComponent(e.target.value)}`)}
              className="rounded-xl bg-slate-950/90 border border-slate-700/80 px-3 py-2 text-xs text-white focus:border-blue-500 focus:outline-none"
            >
              {sessions.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.lost_item.item_name} ↔ {s.found_item.item_name} (
                  {STAGE_LABELS[s.workflow_stage] || s.workflow_stage})
                </option>
              ))}
            </select>
          )}
          <button
            type="button"
            onClick={loadWorkflowData}
            disabled={loading}
            className="inline-flex items-center gap-1.5 rounded-xl bg-white/5 border border-white/10 px-3.5 py-2 text-xs font-medium text-slate-200 hover:bg-white/10 cursor-pointer"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-2xl bg-rose-500/10 border border-rose-500/30 p-4 flex items-center gap-3 text-xs text-rose-200">
          <AlertCircle className="w-5 h-5 text-rose-400 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {loading ? (
        <div className="glass-panel rounded-3xl p-14 flex flex-col items-center justify-center text-slate-400 gap-3">
          <Loader2 className="w-8 h-8 animate-spin text-blue-400" />
          <span className="text-xs">Loading multi-agent workflow session...</span>
        </div>
      ) : !activeSession ? (
        <div className="glass-panel rounded-3xl p-10 text-center space-y-4">
          <Bot className="w-10 h-10 text-violet-400 mx-auto" />
          <h2 className="text-xl font-bold font-display text-white">
            No Verification Sessions Started Yet
          </h2>
          <p className="text-sm text-slate-400 max-w-lg mx-auto">
            Open the <strong className="text-slate-200">AI Matches</strong> page and click{" "}
            <strong className="text-slate-200">&ldquo;Start Verification &amp; Recovery&rdquo;</strong>{" "}
            on any candidate match to dispatch the 6-agent workflow.
          </p>
          <Link
            to="/matches"
            className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 px-5 py-2.5 text-sm font-semibold text-white"
          >
            <Sparkles className="w-4 h-4" />
            Go to AI Matches
          </Link>
        </div>
      ) : (
        <div className="space-y-6">
          {/* Status Summary Banner */}
          <section className="glass-panel rounded-3xl p-6 flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div className="space-y-1">
              <div className="flex flex-wrap items-center gap-2">
                <span className="inline-flex items-center gap-1.5 rounded-full bg-blue-500/15 border border-blue-500/30 px-3 py-1 text-xs font-semibold text-blue-300">
                  Stage: {STAGE_LABELS[activeSession.workflow_stage] || activeSession.workflow_stage}
                </span>
                <span className="inline-flex items-center gap-1 rounded-full bg-violet-500/15 border border-violet-500/30 px-3 py-1 text-xs font-semibold text-violet-300">
                  AI Recommendation: {activeSession.recommendation.replace(/_/g, " ")}
                </span>
              </div>
              <h2 className="text-xl font-bold font-display text-white pt-1">
                {activeSession.lost_item.item_name} ↔ {activeSession.found_item.item_name}
              </h2>
              <p className="text-xs text-slate-400">
                Lost ID: <span className="font-mono">{activeSession.lost_item_id}</span> · Found
                ID: <span className="font-mono">{activeSession.found_item_id}</span>
              </p>
            </div>

            <div className="text-left md:text-right">
              <p className="text-[11px] uppercase tracking-wider text-slate-400">
                Workflow Confidence
              </p>
              <p className="text-3xl font-bold font-display text-cyan-300">
                {activeSession.confidence_score.toFixed(1)}%
              </p>
            </div>
          </section>

          {/* Specialized Agent Evidence Grid */}
          <section className="glass-panel rounded-3xl p-6 space-y-4">
            <div className="flex items-center gap-2">
              <Cpu className="w-5 h-5 text-blue-400" />
              <h3 className="text-lg font-bold font-display text-white">
                Multi-Agent Evidence Log
              </h3>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {activeSession.agent_evidence.map((ev, idx) => (
                <div
                  key={`${ev.agent_name}-${idx}`}
                  className="rounded-2xl bg-slate-900/75 border border-slate-800 p-4 space-y-2"
                >
                  <div className="flex items-center justify-between gap-2">
                    <div>
                      <p className="text-sm font-bold text-white">{ev.agent_name}</p>
                      <p className="text-[11px] text-violet-300">{ev.role}</p>
                    </div>
                    {ev.score_pct !== null && ev.score_pct !== undefined && (
                      <span className="rounded-lg bg-blue-500/15 border border-blue-500/30 px-2.5 py-1 text-xs font-mono font-semibold text-blue-300">
                        {ev.score_pct.toFixed(1)}%
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-slate-300 leading-relaxed">{ev.summary}</p>
                  {ev.findings?.length > 0 && (
                    <ul className="space-y-1 pt-1 border-t border-slate-800/80 text-[11px] text-slate-400 list-disc list-inside">
                      {ev.findings.map((finding, fIdx) => (
                        <li key={fIdx}>{finding}</li>
                      ))}
                    </ul>
                  )}
                </div>
              ))}
            </div>
          </section>

          {/* Ownership Verification Questionnaire & Evaluation */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
            <section className="lg:col-span-7 glass-panel rounded-3xl p-6 space-y-5">
              <div className="flex items-center gap-2">
                <ShieldCheck className="w-5 h-5 text-emerald-400" />
                <div>
                  <h3 className="text-lg font-bold font-display text-white">
                    Ownership Verification Questions
                  </h3>
                  <p className="text-xs text-slate-400">
                    Confidential finder clues remain hidden. Answers are evaluated semantically by
                    the Ownership Verification Agent.
                  </p>
                </div>
              </div>

              <form onSubmit={handleSubmitAnswers} className="space-y-4">
                {activeSession.questions.map((q, index) => (
                  <div key={q.question_id} className="space-y-1.5">
                    <label className="block text-xs font-semibold text-slate-200">
                      {index + 1}. {q.prompt}
                    </label>
                    {q.hint && <p className="text-[11px] text-slate-500">{q.hint}</p>}
                    <input
                      type="text"
                      required
                      value={answerMap[q.question_id] || ""}
                      onChange={(e) =>
                        setAnswerMap((prev) => ({ ...prev, [q.question_id]: e.target.value }))
                      }
                      placeholder="Enter your answer..."
                      className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-4 py-2.5 text-sm text-white placeholder:text-slate-500 focus:border-blue-500 focus:outline-none"
                    />
                  </div>
                ))}

                <button
                  type="submit"
                  disabled={submittingAnswers || activeSession.workflow_stage === "recovered"}
                  className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 px-5 py-2.5 text-xs font-semibold text-white hover:from-blue-500 hover:to-violet-500 disabled:opacity-50 transition cursor-pointer"
                >
                  {submittingAnswers ? (
                    <Loader2 className="w-4 h-4 animate-spin" />
                  ) : (
                    <UserCheck className="w-4 h-4" />
                  )}
                  {submittingAnswers ? "Evaluating Responses..." : "Submit Verification Answers"}
                </button>
              </form>

              {activeSession.evaluation_report && (
                <div className="rounded-2xl bg-slate-900/80 border border-slate-700/80 p-4 space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                      Verification Evaluation Report
                    </span>
                    <span className="font-mono text-sm font-bold text-cyan-300">
                      {activeSession.evaluation_report.overall_confidence_pct.toFixed(1)}% (
                      {activeSession.evaluation_report.consistent_answers_count}/
                      {activeSession.evaluation_report.questions_evaluated} aligned)
                    </span>
                  </div>
                  <p className="text-xs text-slate-200 leading-relaxed">
                    {activeSession.evaluation_report.explanation}
                  </p>
                  <div className="space-y-1.5">
                    {activeSession.evaluation_report.question_breakdown.map((qb) => (
                      <div
                        key={qb.question_id}
                        className="flex items-center justify-between rounded-xl bg-slate-950/70 px-3 py-2 text-xs"
                      >
                        <span className="text-slate-300 capitalize">
                          {qb.attribute_key.replace(/_/g, " ")} — {qb.assessment}
                        </span>
                        <span
                          className={`font-mono font-semibold ${
                            qb.consistent ? "text-emerald-400" : "text-amber-300"
                          }`}
                        >
                          {qb.similarity_pct.toFixed(1)}%
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </section>

            {/* Right Column: Manual Admin Review + Recovery Coordination */}
            <div className="lg:col-span-5 space-y-6">
              {/* Manual Admin Review */}
              <section className="glass-panel rounded-3xl p-6 space-y-4">
                <div className="flex items-center gap-2">
                  <ShieldAlert className="w-5 h-5 text-amber-400" />
                  <div>
                    <h3 className="text-base font-bold font-display text-white">
                      Manual Administrator Review
                    </h3>
                    <p className="text-[11px] text-slate-400">
                      AI recommends outcomes; human/admin oversight approves uncertain cases or
                      physical handover.
                    </p>
                  </div>
                </div>

                <textarea
                  rows={2}
                  value={adminNotes}
                  onChange={(e) => setAdminNotes(e.target.value)}
                  placeholder="Optional administrator review notes..."
                  className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-amber-500 focus:outline-none"
                />

                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    disabled={reviewing}
                    onClick={() => handleAdminReview("approve_for_recovery")}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-500/20 border border-emerald-500/40 px-3.5 py-2 text-xs font-semibold text-emerald-200 hover:bg-emerald-500/30 cursor-pointer"
                  >
                    <CheckCircle2 className="w-3.5 h-3.5" />
                    Approve for Recovery
                  </button>
                  <button
                    type="button"
                    disabled={reviewing}
                    onClick={() => handleAdminReview("reject")}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-rose-500/15 border border-rose-500/35 px-3.5 py-2 text-xs font-semibold text-rose-200 hover:bg-rose-500/25 cursor-pointer"
                  >
                    Reject Claim
                  </button>
                </div>

                {activeSession.admin_decision && (
                  <p className="text-[11px] text-slate-400">
                    Recorded admin decision:{" "}
                    <span className="font-mono text-slate-200">{activeSession.admin_decision}</span>
                  </p>
                )}
              </section>

              {/* Recovery Coordination */}
              <section className="glass-panel rounded-3xl p-6 space-y-4">
                <div className="flex items-center gap-2">
                  <CalendarCheck className="w-5 h-5 text-cyan-400" />
                  <div>
                    <h3 className="text-base font-bold font-display text-white">
                      Coordinate Item Recovery
                    </h3>
                    <p className="text-[11px] text-slate-400">
                      {canScheduleRecovery
                        ? "Verification cleared — schedule pickup and finalize recovery."
                        : "Unlocked after verification passes or administrator approval."}
                    </p>
                  </div>
                </div>

                <form onSubmit={handleCoordinateRecovery} className="space-y-3">
                  <div className="relative">
                    <MapPin className="w-3.5 h-3.5 text-slate-500 absolute left-3 top-3" />
                    <input
                      type="text"
                      required
                      disabled={!canScheduleRecovery}
                      value={pickupLocation}
                      onChange={(e) => setPickupLocation(e.target.value)}
                      placeholder="Safe handover desk (e.g. Campus Security Desk)"
                      className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 pl-9 pr-3.5 py-2 text-xs text-white placeholder:text-slate-500 disabled:opacity-50"
                    />
                  </div>
                  <input
                    type="text"
                    required
                    disabled={!canScheduleRecovery}
                    value={pickupTime}
                    onChange={(e) => setPickupTime(e.target.value)}
                    placeholder="Pickup window (e.g. 2026-12-10 at 15:00)"
                    className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2 text-xs text-white placeholder:text-slate-500 disabled:opacity-50"
                  />
                  <textarea
                    rows={2}
                    required
                    disabled={!canScheduleRecovery}
                    value={instructions}
                    onChange={(e) => setInstructions(e.target.value)}
                    placeholder="Handover instructions (e.g. Present student ID at front desk)"
                    className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2 text-xs text-white placeholder:text-slate-500 disabled:opacity-50"
                  />

                  <label className="flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
                    <input
                      type="checkbox"
                      disabled={!canScheduleRecovery}
                      checked={markRecovered}
                      onChange={(e) => setMarkRecovered(e.target.checked)}
                      className="rounded border-slate-600 bg-slate-900"
                    />
                    Confirm item handed over &amp; mark both reports as Recovered
                  </label>

                  <button
                    type="submit"
                    disabled={!canScheduleRecovery || coordinating}
                    className="w-full inline-flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-cyan-600 to-blue-600 px-4 py-2.5 text-xs font-semibold text-white hover:from-cyan-500 hover:to-blue-500 disabled:opacity-50 cursor-pointer"
                  >
                    {coordinating && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
                    {markRecovered ? "Complete & Mark Recovered" : "Schedule Recovery Handover"}
                  </button>
                </form>

                {activeSession.workflow_stage === "recovered" && (
                  <div className="rounded-xl bg-emerald-500/15 border border-emerald-500/30 p-3 text-xs text-emerald-200 flex items-center gap-2">
                    <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
                    Recovery completed! Dashboard recovered count is updated.
                  </div>
                )}
              </section>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}


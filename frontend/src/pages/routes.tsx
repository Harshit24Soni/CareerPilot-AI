import {
  AlertTriangle,
  Award,
  BarChart3,
  Building2,
  Calendar,
  Compass,
  FileText,
  KanbanSquare,
  LayoutDashboard,
  Send,
  Settings,
  Sparkles,
  Target,
  UserCheck,
} from "lucide-react";
import { Link } from "react-router-dom";
import { buttonVariants } from "@/components/ui/button-variants";
import { EmptyState } from "@/components/ui/states";
import { PagePlaceholder } from "@/pages/PagePlaceholder";

export function OverviewPage() {
  return (
    <PagePlaceholder
      title="Overview"
      description="Live recruitment KPIs, confirmed PPO counts, and applications awaiting human approval."
      phaseLabel="Phase 0 Shell · Live in Phase 5"
      endpointHint="GET /api/v1/analytics/overview"
      icon={LayoutDashboard}
      secondaryLink={{ label: "Open Jan–Apr 2027 Calendar", to: "/calendar" }}
    />
  );
}

export function DiscoverJobsPage() {
  return (
    <PagePlaceholder
      title="Discover Jobs"
      description="Search, filter, sort, save, shortlist, compare, and ingest public ATS or manual job URLs."
      phaseLabel="Phase 0 Shell · Live in Phase 2/5"
      endpointHint="GET /api/v1/jobs · POST /api/v1/discovery/ingest-url"
      icon={Compass}
      secondaryLink={{ label: "View Jan–Apr 2027 Calendar", to: "/calendar" }}
    />
  );
}

export function RecommendedJobsPage() {
  return (
    <PagePlaceholder
      title="Recommended Jobs"
      description="Eligible opportunities scored across all 7 dimensions with transparent match explanations."
      phaseLabel="Phase 0 Shell · Live in Phase 3/5"
      endpointHint="GET /api/v1/jobs?eligibility_status=ELIGIBLE"
      icon={Sparkles}
    />
  );
}

export function PpoOpportunitiesPage() {
  return (
    <PagePlaceholder
      title="PPO Opportunities"
      description="Internships with verified PPO classifications, source excerpts, and evidence citations."
      phaseLabel="Phase 0 Shell · Live in Phase 3/5"
      endpointHint="GET /api/v1/jobs?ppo_status=CONFIRMED&ppo_status=POSSIBLE"
      icon={Award}
    />
  );
}

export function ResumeStudioPage() {
  return (
    <PagePlaceholder
      title="Resume Studio"
      description="Master resume vault, ATS keyword gap analyzer, and factual DOCX/PDF document generation."
      phaseLabel="Phase 0 Shell · Live in Phase 1/4"
      endpointHint="GET /api/v1/resumes · POST /api/v1/resumes/generate"
      icon={FileText}
      secondaryLink={{ label: "Verify Candidate Profile", to: "/profile" }}
    />
  );
}

export function ApplicationCenterPage() {
  return (
    <PagePlaceholder
      title="Application Center"
      description="Application strategy, Playwright form review, and mandatory human approval gate."
      phaseLabel="Phase 0 Shell · Live in Phase 4"
      endpointHint="GET /api/v1/applications · POST /api/v1/applications/{id}/approve"
      icon={Send}
    />
  );
}

export function ApplicationsTrackerPage() {
  return (
    <PagePlaceholder
      title="Applications Tracker"
      description="Track pipeline stages, immutable event timelines, recruiter contacts, and follow-up reminders."
      phaseLabel="Phase 0 Shell · Live in Phase 4/5"
      endpointHint="GET /api/v1/applications · GET /api/v1/applications/{id}/timeline"
      icon={KanbanSquare}
    />
  );
}

export function CompanyExplorerPage() {
  return (
    <PagePlaceholder
      title="Company Explorer"
      description="Target company registry, ATS board bindings, and source health circuit-breaker status."
      phaseLabel="Phase 0 Shell · Live in Phase 2/5"
      endpointHint="GET /api/v1/companies · GET /api/v1/sources/health"
      icon={Building2}
    />
  );
}

export function SkillGapAnalysisPage() {
  return (
    <PagePlaceholder
      title="Skill Gap Analysis"
      description="Compare demanded skills across active postings against verified candidate qualifications."
      phaseLabel="Phase 0 Shell · Live in Phase 5"
      endpointHint="GET /api/v1/analytics/skills"
      icon={Target}
    />
  );
}

export function AnalyticsPage() {
  return (
    <PagePlaceholder
      title="Analytics"
      description="PostgreSQL-derived funnel conversion, source reliability, location, and PPO distribution metrics."
      phaseLabel="Phase 0 Shell · Live in Phase 5"
      endpointHint="GET /api/v1/analytics/*"
      icon={BarChart3}
    />
  );
}

export function SettingsPage() {
  return (
    <PagePlaceholder
      title="Settings"
      description="Configurable 7-dimension scoring weights, target Indian cities, AI provider consent, and audit logs."
      phaseLabel="Phase 0 Shell · Live in Phase 3/6"
      endpointHint="GET /api/v1/settings · GET /api/v1/audit/logs"
      icon={Settings}
    />
  );
}

export function CandidateProfilePage() {
  return (
    <PagePlaceholder
      title="Candidate Profile"
      description="Editable master profile, academic constraints, and explicit verification of extracted resume records."
      phaseLabel="Phase 0 Shell · Live in Phase 1"
      endpointHint="GET /api/v1/candidate/profile · POST /api/v1/candidate/{section}/{id}/verify"
      icon={UserCheck}
    />
  );
}

export function OpportunityCalendarPage() {
  return (
    <PagePlaceholder
      title="Jan–Apr 2027 Calendar"
      description="Expected internship start dates, application deadlines, follow-ups, and exam blackout conflict checks."
      phaseLabel="Phase 0 Shell · Live in Phase 5"
      endpointHint="GET /api/v1/calendar/opportunities?from_date=2027-01-01&to_date=2027-04-30"
      icon={Calendar}
    />
  );
}

export function NotFoundPage() {
  return (
    <EmptyState
      icon={AlertTriangle}
      title="Page not found"
      description="The requested CareerPilot route does not exist."
      action={
        <Link
          to="/"
          className={buttonVariants({ variant: "outline", size: "sm" })}
        >
          Return to Overview
        </Link>
      }
    />
  );
}

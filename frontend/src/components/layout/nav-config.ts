import type { LucideIcon } from "lucide-react";
import {
  Award,
  BarChart3,
  Briefcase,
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

export interface NavItem {
  id: string;
  label: string;
  to: string;
  icon: LucideIcon;
  description: string;
}

/**
 * All 11 primary navigation views mandated by MASTER_SPEC.md §21.
 */
export const PRIMARY_NAV_ITEMS: NavItem[] = [
  {
    id: "overview",
    label: "Overview",
    to: "/",
    icon: LayoutDashboard,
    description: "Recruitment KPIs, approval queue, and daily discovery summary.",
  },
  {
    id: "discover",
    label: "Discover Jobs",
    to: "/discover",
    icon: Compass,
    description: "Search, filter, sort, save, shortlist, and ingest job URLs.",
  },
  {
    id: "recommended",
    label: "Recommended Jobs",
    to: "/recommended",
    icon: Sparkles,
    description: "Eligible opportunities ranked by the 7-dimension match engine.",
  },
  {
    id: "ppo",
    label: "PPO Opportunities",
    to: "/ppo",
    icon: Award,
    description: "Internships with verified PPO evidence, excerpts, and citations.",
  },
  {
    id: "resume-studio",
    label: "Resume Studio",
    to: "/resume-studio",
    icon: FileText,
    description: "Master resume vault, ATS keyword gaps, and factual DOCX/PDF builds.",
  },
  {
    id: "application-center",
    label: "Application Center",
    to: "/applications",
    icon: Send,
    description: "Strategy prep, field review, and mandatory human approval gate.",
  },
  {
    id: "applications-tracker",
    label: "Applications Tracker",
    to: "/tracker",
    icon: KanbanSquare,
    description: "Pipeline stages, timelines, recruiter contacts, and follow-ups.",
  },
  {
    id: "company-explorer",
    label: "Company Explorer",
    to: "/companies",
    icon: Building2,
    description: "Target company registry, ATS boards, and source health monitoring.",
  },
  {
    id: "skill-gap",
    label: "Skill Gap Analysis",
    to: "/skill-gap",
    icon: Target,
    description: "Market skill demand versus verified candidate skill coverage.",
  },
  {
    id: "analytics",
    label: "Analytics",
    to: "/analytics",
    icon: BarChart3,
    description: "Database-derived funnel, source reliability, and PPO metrics.",
  },
  {
    id: "settings",
    label: "Settings",
    to: "/settings",
    icon: Settings,
    description: "Scoring weights, target cities, AI consent, and audit logs.",
  },
];

export const UTILITY_NAV_ITEMS: NavItem[] = [
  {
    id: "calendar",
    label: "Jan–Apr 2027 Calendar",
    to: "/calendar",
    icon: Calendar,
    description: "Expected start dates, deadlines, and exam blackout schedule.",
  },
  {
    id: "profile",
    label: "Candidate Profile",
    to: "/profile",
    icon: UserCheck,
    description: "Master candidate record and verification of extracted fields.",
  },
];

export const BRAND_ICON = Briefcase;

export function getRouteMetadata(pathname: string): NavItem | null {
  const all = [...PRIMARY_NAV_ITEMS, ...UTILITY_NAV_ITEMS];
  return all.find((item) => item.to === pathname) ?? null;
}

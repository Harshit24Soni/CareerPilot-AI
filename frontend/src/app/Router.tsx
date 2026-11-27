import { BrowserRouter, Route, Routes } from "react-router-dom";
import { AppShell } from "@/components/layout/AppShell";
import {
  AnalyticsPage,
  ApplicationCenterPage,
  ApplicationsTrackerPage,
  CandidateProfilePage,
  CompanyExplorerPage,
  DiscoverJobsPage,
  NotFoundPage,
  OpportunityCalendarPage,
  OverviewPage,
  PpoOpportunitiesPage,
  RecommendedJobsPage,
  ResumeStudioPage,
  SettingsPage,
  SkillGapAnalysisPage,
} from "@/pages/routes";

export function AppRoutes() {
  return (
    <Routes>
      <Route element={<AppShell />}>
        <Route index element={<OverviewPage />} />
        <Route path="discover" element={<DiscoverJobsPage />} />
        <Route path="recommended" element={<RecommendedJobsPage />} />
        <Route path="ppo" element={<PpoOpportunitiesPage />} />
        <Route path="resume-studio" element={<ResumeStudioPage />} />
        <Route path="applications" element={<ApplicationCenterPage />} />
        <Route path="tracker" element={<ApplicationsTrackerPage />} />
        <Route path="companies" element={<CompanyExplorerPage />} />
        <Route path="skill-gap" element={<SkillGapAnalysisPage />} />
        <Route path="analytics" element={<AnalyticsPage />} />
        <Route path="settings" element={<SettingsPage />} />
        <Route path="profile" element={<CandidateProfilePage />} />
        <Route path="calendar" element={<OpportunityCalendarPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}

export function AppRouter() {
  return (
    <BrowserRouter>
      <AppRoutes />
    </BrowserRouter>
  );
}

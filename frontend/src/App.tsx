import { Navigate, Route, Routes } from "react-router-dom";
import { CamerasProvider } from "./features/cameras/CamerasProvider";
import { PetsProvider } from "./features/pets/PetsProvider";
import { AppLayout } from "./layouts/AppLayout";
import { AnalyticsPage } from "./pages/AnalyticsPage";
import { DashboardPage } from "./pages/DashboardPage";
import { MonitoringPage } from "./pages/MonitoringPage";
import { NotificationsPage } from "./pages/NotificationsPage";
import { PetsPage } from "./pages/PetsPage";
import { SettingsPage } from "./pages/SettingsPage";

export function App() {
  return (
    <CamerasProvider>
      <PetsProvider>
        <Routes>
          <Route element={<AppLayout />}>
            <Route index element={<DashboardPage />} />
            <Route path="pets" element={<PetsPage />} />
            <Route path="monitoring" element={<MonitoringPage />} />
            <Route path="notifications" element={<NotificationsPage />} />
            <Route path="analytics" element={<AnalyticsPage />} />
            <Route path="settings" element={<SettingsPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </PetsProvider>
    </CamerasProvider>
  );
}

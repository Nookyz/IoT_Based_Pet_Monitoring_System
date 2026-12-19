import type { ReactNode } from "react";
import { NavLink, Outlet } from "react-router-dom";
import {
  BellIcon,
  ChartIcon,
  DashboardIcon,
  MonitoringIcon,
  PawIcon,
  SlidersIcon,
} from "../components/Icons";

const NAV_ITEMS: { to: string; label: string; icon: ReactNode }[] = [
  { to: "/", label: "Dashboard", icon: <DashboardIcon /> },
  { to: "/pets", label: "Pets", icon: <PawIcon /> },
  { to: "/monitoring", label: "Monitoring", icon: <MonitoringIcon /> },
  { to: "/notifications", label: "Notifications", icon: <BellIcon /> },
  { to: "/analytics", label: "Analytics", icon: <ChartIcon /> },
  { to: "/settings", label: "Settings", icon: <SlidersIcon /> },
];

export function AppLayout() {
  return (
    <div className="shell">
      <aside className="rail">
        <div className="brand">
          <span className="brand-mark">
            <PawIcon />
          </span>
          Pet Watcher
        </div>
        <nav aria-label="Main">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === "/"}
              title={item.label}
            >
              {item.icon}
              <span>{item.label}</span>
            </NavLink>
          ))}
        </nav>
      </aside>
      <main className="content">
        <Outlet />
      </main>
    </div>
  );
}

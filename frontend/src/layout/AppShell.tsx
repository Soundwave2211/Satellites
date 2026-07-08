import { NavLink, useNavigate } from 'react-router-dom';
import {
  ArrowUpTrayIcon,
  BeakerIcon,
  ChartBarIcon,
  CircleStackIcon,
  ClockIcon,
  Cog6ToothIcon,
  DocumentChartBarIcon,
  HomeIcon,
  InformationCircleIcon,
  QuestionMarkCircleIcon,
  SignalIcon
} from '@heroicons/react/24/outline';
import { Bell, Search } from 'lucide-react';
import { motion } from 'framer-motion';
import type { ReactNode } from 'react';

const navItems = [
  { to: '/app', label: 'Dashboard', icon: HomeIcon },
  { to: '/app/import', label: 'Import Data', icon: CircleStackIcon },
  { to: '/app/train', label: 'Train Models', icon: BeakerIcon },
  { to: '/app/upload', label: 'Upload Telemetry', icon: ArrowUpTrayIcon },
  { to: '/app/analysis', label: 'Analysis', icon: ChartBarIcon },
  { to: '/app/live', label: 'Live Monitoring', icon: SignalIcon },
  { to: '/app/history', label: 'History', icon: ClockIcon },
  { to: '/app/reports', label: 'Reports', icon: DocumentChartBarIcon },
  { to: '/app/models', label: 'Models', icon: InformationCircleIcon },
  { to: '/app/settings', label: 'Settings', icon: Cog6ToothIcon },
  { to: '/app/help', label: 'Help', icon: QuestionMarkCircleIcon }
];

export default function AppShell({ children }: { children: ReactNode }) {
  const navigate = useNavigate();

  function handleSearch(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const query = String(form.get('query') || '').trim();
    if (query) navigate(`/app/history?q=${encodeURIComponent(query)}`);
  }

  return (
    <div className="mission-shell">
      <aside className="sidebar">
        <div className="brand-block">
          <div className="brand-mark">SD</div>
          <div>
            <strong>SatLog Doctor</strong>
            <span>Mission Health AI</span>
          </div>
        </div>
        <nav className="sidebar-nav">
          {navItems.map((item) => (
            <NavLink key={item.to} to={item.to} className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
              <item.icon />
              <span>{item.label}</span>
            </NavLink>
          ))}
        </nav>
      </aside>

      <div className="mission-main">
        <header className="mission-topbar">
          <form className="global-search" onSubmit={handleSearch}>
            <Search size={17} />
            <input name="query" placeholder="Search satellite, timestamp, subsystem, error..." />
          </form>
          <div className="notification-pill">
            <Bell size={17} />
            <span>Alerts ready</span>
          </div>
        </header>
        <motion.main className="page-content" initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.25 }}>
          {children}
        </motion.main>
      </div>
    </div>
  );
}

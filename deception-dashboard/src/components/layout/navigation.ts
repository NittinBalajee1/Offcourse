import {
  Activity,
  Bell,
  ChartNoAxesCombined,
  FolderSearch,
  Globe2,
  LayoutDashboard,
  Map,
  Radar,
  Server,
  Settings2,
} from 'lucide-react';
export const navigation = [
  {
    label: 'Monitor',
    items: [
      { to: '/', label: 'Overview', icon: LayoutDashboard },
      { to: '/activity', label: 'Live Activity', icon: Activity },
      { to: '/honeypots', label: 'Honeypots', icon: Server },
      { to: '/siem', label: 'SIEM', icon: Radar },
      { to: '/alerts', label: 'Alerts', icon: Bell },
    ],
  },
  {
    label: 'Investigate',
    items: [
      { to: '/investigations', label: 'Investigations', icon: FolderSearch },
      { to: '/sources', label: 'Source Intelligence', icon: Globe2 },
      { to: '/geography', label: 'Geographic Activity', icon: Map },
    ],
  },
  { label: 'System', items: [{ to: '/settings', label: 'Settings', icon: Settings2 }] },
];
export const ActivityChartIcon = ChartNoAxesCombined;

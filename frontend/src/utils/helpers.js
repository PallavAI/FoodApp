import axios from "axios";

export const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
export const API = `${BACKEND_URL}/api`;

export const getGreeting = () => {
  const hour = new Date().getHours();
  if (hour < 12) return { text: "Good Morning", icon: require("lucide-react").Sunrise };
  if (hour < 17) return { text: "Good Afternoon", icon: require("lucide-react").Sun };
  return { text: "Good Evening", icon: require("lucide-react").Moon };
};

export const getDayOfWeek = () => {
  return new Date().toLocaleDateString('en-IN', { weekday: 'long' });
};

export const getDayTabLabels = () => {
  const today = new Date();
  const tomorrow = new Date(today);
  tomorrow.setDate(tomorrow.getDate() + 1);
  const dayAfter = new Date(today);
  dayAfter.setDate(dayAfter.getDate() + 2);

  const formatShort = (d) => d.toLocaleDateString('en-IN', { weekday: 'short', day: 'numeric', month: 'short' });

  return [
    { key: 'today', label: 'Today', dateStr: today.toISOString().split('T')[0] },
    { key: 'tomorrow', label: formatShort(tomorrow), dateStr: tomorrow.toISOString().split('T')[0] },
    { key: 'dayAfter', label: formatShort(dayAfter), dateStr: dayAfter.toISOString().split('T')[0] },
    { key: 'history', label: 'History', dateStr: null },
  ];
};

export { axios };

import { useState, useEffect } from "react";
import "@/App.css";
import { BrowserRouter, Routes, Route, Link, useLocation } from "react-router-dom";
import axios from "axios";
import { Toaster } from "@/components/ui/sonner";
import {
  ChefHat,
  Home as HomeIcon,
  BookOpen,
  UserCircle,
  X
} from "lucide-react";
import { Button } from "@/components/ui/button";
import HomePage from "./pages/HomePage";
import HistoryPage from "./pages/HistoryPage";
import LibraryPage from "./pages/LibraryPage";
import ProfilePage from "./pages/ProfilePage";
import AdminPage from "./pages/AdminPage";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Navigation Component
const Navigation = () => {
  const location = useLocation();
  const userName = localStorage.getItem("userName");
  
  const handleLogout = () => {
    localStorage.removeItem("userName");
    localStorage.removeItem("userEmail");
    localStorage.removeItem("userId");
    localStorage.removeItem("memberId");
    localStorage.removeItem("todaysMeals");
    localStorage.removeItem("todaysMealsDate");
    localStorage.removeItem("mealPlans");
    localStorage.removeItem("hasSeenWelcome");
    localStorage.removeItem("learningBannerDismissed");
    localStorage.removeItem("userSignupDate");
    window.location.href = "/";
  };
  
  return (
    <nav className="sticky top-0 z-50 bg-background/80 backdrop-blur-lg border-b border-border/40">
      <div className="app-container py-4 flex items-center justify-between">
        <Link to="/" className="flex items-center gap-2 group" data-testid="nav-logo">
          <div className="w-10 h-10 rounded-full bg-primary/10 flex items-center justify-center group-hover:bg-primary/20 transition-colors">
            <ChefHat size={20} className="text-primary" strokeWidth={1.5} />
          </div>
          <span className="font-semibold text-foreground hidden sm:block">Aaj Khane</span>
        </Link>
        
        <div className="flex items-center gap-1 sm:gap-2">
          {userName && (
            <span className="text-sm text-muted-foreground mr-2 hidden md:block">
              Hi, {userName}
            </span>
          )}
          <Link to="/" data-testid="nav-home">
            <Button 
              variant={location.pathname === "/" ? "secondary" : "ghost"}
              className="rounded-full px-3 sm:px-4"
              size="sm"
            >
              <HomeIcon size={18} strokeWidth={1.5} />
              <span className="ml-2 hidden sm:inline">Plan</span>
            </Button>
          </Link>
          <Link to="/library" data-testid="nav-library">
            <Button 
              variant={location.pathname === "/library" ? "secondary" : "ghost"}
              className="rounded-full px-3 sm:px-4"
              size="sm"
            >
              <BookOpen size={18} strokeWidth={1.5} />
              <span className="ml-2 hidden sm:inline">All Meals</span>
            </Button>
          </Link>
          <Link to="/profile" data-testid="nav-profile">
            <Button 
              variant={location.pathname === "/profile" ? "secondary" : "ghost"}
              className="rounded-full px-3 sm:px-4"
              size="sm"
            >
              <UserCircle size={18} strokeWidth={1.5} />
              <span className="ml-2 hidden sm:inline">Profile</span>
            </Button>
          </Link>
          {userName && (
            <Button 
              variant="ghost"
              className="rounded-full text-muted-foreground hover:text-foreground px-3"
              size="sm"
              onClick={handleLogout}
              data-testid="logout-btn"
            >
              <X size={18} strokeWidth={1.5} />
            </Button>
          )}
        </div>
      </div>
    </nav>
  );
};

// Footer
const Footer = () => (
  <footer className="border-t border-border/40 mt-16">
    <div className="app-container py-8 text-center">
      <p className="text-sm text-muted-foreground">
        Food should nourish, not stress. Made with <span className="text-primary">care</span>.
      </p>
    </div>
  </footer>
);

// Main App
function App() {
  const [isLoggedIn, setIsLoggedIn] = useState(() => !!localStorage.getItem("userName"));

  // Seed database once on app startup
  useEffect(() => {
    axios.post(`${API}/seed`).catch(() => {});
  }, []);

  // Listen for storage changes to update login state
  useEffect(() => {
    const checkLogin = () => {
      const loggedIn = !!localStorage.getItem("userName");
      setIsLoggedIn(prev => {
        if (prev !== loggedIn) return loggedIn;
        return prev;
      });
    };
    window.addEventListener("storage", checkLogin);
    window.addEventListener("loginStateChanged", checkLogin);
    return () => {
      window.removeEventListener("storage", checkLogin);
      window.removeEventListener("loginStateChanged", checkLogin);
    };
  }, []);

  return (
    <div className="min-h-screen flex flex-col">
      <BrowserRouter>
        {isLoggedIn && <Navigation />}
        <main className="flex-1">
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/history" element={<HistoryPage />} />
            <Route path="/library" element={<LibraryPage />} />
            <Route path="/profile" element={<ProfilePage />} />
            <Route path="/admin" element={<AdminPage />} />
          </Routes>
        </main>
        {isLoggedIn && <Footer />}
      </BrowserRouter>
      <Toaster position="bottom-center" richColors />
    </div>
  );
}

export default App;

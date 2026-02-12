import { useState, useEffect, useCallback } from "react";
import "@/App.css";
import { BrowserRouter, Routes, Route, Link, useLocation } from "react-router-dom";
import axios from "axios";
import { Toaster } from "@/components/ui/sonner";
import { toast } from "sonner";
import { 
  Sun, 
  Sunrise, 
  Moon, 
  Clock, 
  Leaf, 
  RefreshCw, 
  ChefHat,
  Utensils,
  Home as HomeIcon,
  BookOpen,
  Heart,
  X,
  Check,
  ArrowLeft,
  Sparkles
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Helper to get time-based greeting
const getGreeting = () => {
  const hour = new Date().getHours();
  if (hour < 12) return { text: "Good Morning", icon: Sunrise, mealFocus: "breakfast" };
  if (hour < 17) return { text: "Good Afternoon", icon: Sun, mealFocus: "lunch" };
  return { text: "Good Evening", icon: Moon, mealFocus: "dinner" };
};

// Helper to get day of week
const getDayOfWeek = () => {
  return new Date().toLocaleDateString('en-US', { weekday: 'long' });
};

// Meal Card Component
const MealCard = ({ meal, showReason, reason, onRefresh, isLoading, size = "default" }) => {
  const mealTypeIcons = {
    breakfast: Sunrise,
    lunch: Sun,
    dinner: Moon
  };
  const Icon = mealTypeIcons[meal?.meal_type] || Utensils;

  if (!meal) {
    return (
      <div 
        className={`meal-card flex items-center justify-center ${size === "large" ? "min-h-[300px]" : "min-h-[200px]"}`}
        data-testid="meal-card-empty"
      >
        <p className="text-muted-foreground">No meal available</p>
      </div>
    );
  }

  return (
    <div 
      className={`meal-card group ${size === "large" ? "" : ""}`}
      data-testid={`meal-card-${meal.meal_type}`}
    >
      <div className="meal-image-container">
        <img 
          src={meal.image_url || "https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=800"}
          alt={meal.name}
          className="meal-image"
          loading="lazy"
        />
        <div className="absolute top-4 left-4 flex gap-2">
          <span className="tag tag-meal-type flex items-center gap-1">
            <Icon size={12} strokeWidth={1.5} />
            {meal.meal_type}
          </span>
          {meal.is_vegetarian && (
            <span className="tag tag-vegetarian flex items-center gap-1">
              <Leaf size={12} strokeWidth={1.5} />
              Veg
            </span>
          )}
        </div>
        {onRefresh && (
          <button
            onClick={onRefresh}
            disabled={isLoading}
            className="absolute top-4 right-4 p-2 bg-white/90 backdrop-blur rounded-full shadow-sm hover:bg-white transition-all duration-300 opacity-0 group-hover:opacity-100"
            data-testid={`refresh-${meal.meal_type}`}
          >
            <RefreshCw size={16} className={isLoading ? "animate-spin" : ""} strokeWidth={1.5} />
          </button>
        )}
      </div>
      <div className="p-6 md:p-8">
        <div className="flex items-start justify-between gap-4 mb-3">
          <div>
            <h3 className="heading-section text-xl md:text-2xl">{meal.name}</h3>
            {meal.name_hindi && (
              <p className="text-muted-foreground text-sm mt-0.5">{meal.name_hindi}</p>
            )}
          </div>
          <div className="flex items-center gap-1 text-muted-foreground shrink-0">
            <Clock size={14} strokeWidth={1.5} />
            <span className="text-sm">{meal.prep_time} min</span>
          </div>
        </div>
        <p className="text-body text-sm md:text-base line-clamp-2">{meal.description}</p>
        {showReason && reason && (
          <p className="mt-4 text-sm text-primary font-medium italic">"{reason}"</p>
        )}
        {meal.tags && meal.tags.length > 0 && (
          <div className="flex flex-wrap gap-2 mt-4">
            {meal.tags.slice(0, 3).map((tag, idx) => (
              <span key={idx} className="text-xs text-muted-foreground bg-muted px-2 py-1 rounded-full">
                {tag}
              </span>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

// Navigation Component
const Navigation = () => {
  const location = useLocation();
  
  return (
    <nav className="sticky top-0 z-50 bg-background/80 backdrop-blur-lg border-b border-border/40">
      <div className="app-container py-4 flex items-center justify-between">
        <Link to="/" className="flex items-center gap-2 group" data-testid="nav-logo">
          <div className="w-10 h-10 rounded-full bg-primary/10 flex items-center justify-center group-hover:bg-primary/20 transition-colors">
            <ChefHat size={20} className="text-primary" strokeWidth={1.5} />
          </div>
          <span className="font-semibold text-foreground hidden sm:block">Aaj Khane</span>
        </Link>
        
        <div className="flex items-center gap-2">
          <Link to="/" data-testid="nav-home">
            <Button 
              variant={location.pathname === "/" ? "secondary" : "ghost"}
              className="rounded-full"
            >
              <HomeIcon size={18} strokeWidth={1.5} />
              <span className="ml-2 hidden sm:inline">Today</span>
            </Button>
          </Link>
          <Link to="/library" data-testid="nav-library">
            <Button 
              variant={location.pathname === "/library" ? "secondary" : "ghost"}
              className="rounded-full"
            >
              <BookOpen size={18} strokeWidth={1.5} />
              <span className="ml-2 hidden sm:inline">All Meals</span>
            </Button>
          </Link>
        </div>
      </div>
    </nav>
  );
};

// Home Page
const HomePage = () => {
  const [suggestions, setSuggestions] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState({ breakfast: false, lunch: false, dinner: false });
  const greeting = getGreeting();
  const GreetingIcon = greeting.icon;

  const fetchSuggestions = useCallback(async () => {
    try {
      setLoading(true);
      // First seed the database
      await axios.post(`${API}/seed`);
      // Then fetch today's suggestions
      const response = await axios.get(`${API}/today`);
      setSuggestions(response.data);
    } catch (e) {
      console.error("Error fetching suggestions:", e);
      toast.error("Couldn't load today's meals");
    } finally {
      setLoading(false);
    }
  }, []);

  const refreshMeal = async (mealType) => {
    try {
      setRefreshing(prev => ({ ...prev, [mealType]: true }));
      const response = await axios.post(`${API}/recommend`, { meal_type: mealType });
      setSuggestions(prev => ({
        ...prev,
        [mealType]: response.data.meal
      }));
      toast.success(`New ${mealType} suggestion!`);
    } catch (e) {
      console.error("Error refreshing meal:", e);
      toast.error("Couldn't get a new suggestion");
    } finally {
      setRefreshing(prev => ({ ...prev, [mealType]: false }));
    }
  };

  useEffect(() => {
    fetchSuggestions();
  }, [fetchSuggestions]);

  if (loading) {
    return (
      <div className="app-container py-16 flex flex-col items-center justify-center min-h-[60vh]" data-testid="loading-state">
        <div className="w-16 h-16 rounded-full bg-primary/10 flex items-center justify-center mb-6 animate-pulse">
          <ChefHat size={32} className="text-primary" strokeWidth={1.5} />
        </div>
        <p className="text-muted-foreground animate-fade-in">Finding today's meals...</p>
      </div>
    );
  }

  return (
    <div className="app-container py-8 md:py-12" data-testid="home-page">
      {/* Hero Section */}
      <section className="mb-12 md:mb-16 animate-fade-in-up">
        <div className="flex items-center gap-3 mb-4">
          <div className="w-12 h-12 rounded-full bg-primary/10 flex items-center justify-center">
            <GreetingIcon size={24} className="text-primary" strokeWidth={1.5} />
          </div>
          <div>
            <p className="text-caption">{getDayOfWeek()}</p>
            <h1 className="heading-display text-3xl md:text-4xl">{greeting.text}</h1>
          </div>
        </div>
        <p className="text-body text-lg max-w-xl mt-4">
          Here's what you could have today. No stress, no decision fatigue — just simple, comforting choices.
        </p>
      </section>

      {/* Today's Suggestions */}
      <section className="space-y-8">
        <div className="flex items-center justify-between">
          <h2 className="heading-section">Today's Suggestions</h2>
          <Button 
            variant="ghost" 
            className="rounded-full text-sm"
            onClick={fetchSuggestions}
            data-testid="refresh-all-btn"
          >
            <RefreshCw size={16} strokeWidth={1.5} className="mr-2" />
            Refresh All
          </Button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 md:gap-8">
          {/* Breakfast */}
          <div className="animate-fade-in-up animation-delay-100">
            <MealCard 
              meal={suggestions?.breakfast}
              showReason={true}
              reason="A gentle start to your day"
              onRefresh={() => refreshMeal("breakfast")}
              isLoading={refreshing.breakfast}
            />
          </div>
          
          {/* Lunch */}
          <div className="animate-fade-in-up animation-delay-200">
            <MealCard 
              meal={suggestions?.lunch}
              showReason={true}
              reason="Balanced and nourishing"
              onRefresh={() => refreshMeal("lunch")}
              isLoading={refreshing.lunch}
            />
          </div>
          
          {/* Dinner */}
          <div className="animate-fade-in-up animation-delay-300">
            <MealCard 
              meal={suggestions?.dinner}
              showReason={true}
              reason="Easy on the evening"
              onRefresh={() => refreshMeal("dinner")}
              isLoading={refreshing.dinner}
            />
          </div>
        </div>
      </section>

      {/* Quick Decide Section */}
      <section className="mt-16 md:mt-24 text-center animate-fade-in-up animation-delay-400">
        <div className="max-w-md mx-auto">
          <h2 className="heading-section mb-4">Can't decide?</h2>
          <p className="text-body mb-6">
            Let us pick one for you based on the time of day and your preferences.
          </p>
          <Button 
            className="btn-primary text-base px-8 py-4"
            onClick={() => {
              const mealType = greeting.mealFocus;
              refreshMeal(mealType);
              toast.success(`Here's a new ${mealType} idea!`);
            }}
            data-testid="decide-for-me-btn"
          >
            Decide for me
          </Button>
        </div>
      </section>
    </div>
  );
};

// Library Page
const LibraryPage = () => {
  const [meals, setMeals] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeFilter, setActiveFilter] = useState("all");

  useEffect(() => {
    const fetchMeals = async () => {
      try {
        setLoading(true);
        // Seed first
        await axios.post(`${API}/seed`);
        // Then fetch
        const response = await axios.get(`${API}/meals`);
        setMeals(response.data);
      } catch (e) {
        console.error("Error fetching meals:", e);
        toast.error("Couldn't load meals");
      } finally {
        setLoading(false);
      }
    };

    fetchMeals();
  }, []);

  const filteredMeals = activeFilter === "all" 
    ? meals 
    : meals.filter(m => m.meal_type === activeFilter);

  if (loading) {
    return (
      <div className="app-container py-16 flex flex-col items-center justify-center min-h-[60vh]" data-testid="library-loading">
        <div className="w-16 h-16 rounded-full bg-primary/10 flex items-center justify-center mb-6 animate-pulse">
          <BookOpen size={32} className="text-primary" strokeWidth={1.5} />
        </div>
        <p className="text-muted-foreground animate-fade-in">Loading meal library...</p>
      </div>
    );
  }

  return (
    <div className="app-container py-8 md:py-12" data-testid="library-page">
      {/* Header */}
      <section className="mb-8 md:mb-12 animate-fade-in-up">
        <h1 className="heading-display text-3xl md:text-4xl mb-4">Meal Library</h1>
        <p className="text-body text-lg max-w-xl">
          Browse all available meals. Each one chosen for simplicity and comfort.
        </p>
      </section>

      {/* Filter Tabs */}
      <section className="mb-8 animate-fade-in-up animation-delay-100">
        <Tabs value={activeFilter} onValueChange={setActiveFilter}>
          <TabsList className="bg-muted/50 p-1 rounded-full">
            <TabsTrigger 
              value="all" 
              className="rounded-full px-4 data-[state=active]:bg-white data-[state=active]:shadow-sm"
              data-testid="filter-all"
            >
              All ({meals.length})
            </TabsTrigger>
            <TabsTrigger 
              value="breakfast" 
              className="rounded-full px-4 data-[state=active]:bg-white data-[state=active]:shadow-sm"
              data-testid="filter-breakfast"
            >
              <Sunrise size={14} className="mr-1" strokeWidth={1.5} />
              Breakfast
            </TabsTrigger>
            <TabsTrigger 
              value="lunch" 
              className="rounded-full px-4 data-[state=active]:bg-white data-[state=active]:shadow-sm"
              data-testid="filter-lunch"
            >
              <Sun size={14} className="mr-1" strokeWidth={1.5} />
              Lunch
            </TabsTrigger>
            <TabsTrigger 
              value="dinner" 
              className="rounded-full px-4 data-[state=active]:bg-white data-[state=active]:shadow-sm"
              data-testid="filter-dinner"
            >
              <Moon size={14} className="mr-1" strokeWidth={1.5} />
              Dinner
            </TabsTrigger>
          </TabsList>
        </Tabs>
      </section>

      {/* Meals Grid */}
      <section className="animate-fade-in-up animation-delay-200">
        {filteredMeals.length === 0 ? (
          <div className="text-center py-16" data-testid="no-meals">
            <p className="text-muted-foreground">No meals found</p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 md:gap-8">
            {filteredMeals.map((meal, index) => (
              <div 
                key={meal.id} 
                className="animate-fade-in"
                style={{ animationDelay: `${index * 50}ms` }}
              >
                <MealCard meal={meal} />
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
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
  return (
    <div className="min-h-screen flex flex-col">
      <BrowserRouter>
        <Navigation />
        <main className="flex-1">
          <Routes>
            <Route path="/" element={<HomePage />} />
            <Route path="/library" element={<LibraryPage />} />
          </Routes>
        </main>
        <Footer />
      </BrowserRouter>
      <Toaster position="bottom-center" richColors />
    </div>
  );
}

export default App;

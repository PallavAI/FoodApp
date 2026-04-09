import { useState, useEffect, useCallback, useRef } from "react";
import "@/App.css";
import { BrowserRouter, Routes, Route, Link, useLocation, useNavigate } from "react-router-dom";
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
  Sparkles,
  ArrowRight,
  Smile,
  Brain,
  HeartHandshake,
  History,
  Calendar,
  Star,
  Shield,
  LogOut,
  Upload,
  Plus,
  Users,
  BarChart3,
  ChevronDown,
  ChevronUp,
  ChevronRight,
  Flame,
  UserCircle,
  Pencil,
  Info,
  Share2
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Welcome/Login Page Component
const WelcomePage = ({ onEnter }) => {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [emailError, setEmailError] = useState("");
  const [isAnimating, setIsAnimating] = useState(false);
  const [isLoading, setIsLoading] = useState(false);

  const validateEmail = (email) => {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return emailRegex.test(email);
  };

  const handleEmailChange = (e) => {
    const value = e.target.value;
    setEmail(value);
    if (value && !validateEmail(value)) {
      setEmailError("Please enter a valid email");
    } else {
      setEmailError("");
    }
  };

  const handleEnter = async () => {
    if (!name.trim()) {
      toast.error("Please enter your name");
      return;
    }
    if (!email.trim()) {
      toast.error("Please enter your email");
      return;
    }
    if (!validateEmail(email)) {
      toast.error("Please enter a valid email");
      return;
    }

    setIsLoading(true);
    try {
      // Call backend to login/register
      const response = await axios.post(`${API}/auth/login`, {
        email: email.trim().toLowerCase(),
        name: name.trim()
      });

      const userData = response.data;
      
      // Save to localStorage
      localStorage.setItem("userName", userData.name);
      localStorage.setItem("userEmail", userData.email);
      localStorage.setItem("userId", userData.id);

      setIsAnimating(true);
      setTimeout(() => {
        onEnter(userData.name, userData.email, userData);
        if (userData.is_new) {
          toast.success(`Welcome, ${userData.name}!`);
        } else {
          toast.success(`Welcome back, ${userData.name}!`);
        }
      }, 300);
    } catch (error) {
      console.error("Login error:", error);
      toast.error("Something went wrong. Please try again.");
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === "Enter") {
      handleEnter();
    }
  };

  const benefits = [
    {
      title: "No More Decision Fatigue",
      description: "Stop overthinking what to eat. We'll suggest, you just pick."
    },
    {
      title: "Peace at Mealtimes",
      description: "End the daily 'what to cook?' stress with simple choices."
    },
    {
      title: "Food That Feels Right",
      description: "Comfort meals suited to your day, time, and mood."
    }
  ];

  return (
    <div className={`min-h-screen flex flex-col items-center justify-center px-6 py-12 transition-opacity duration-300 ${isAnimating ? 'opacity-0' : 'opacity-100'}`} data-testid="welcome-page">
      {/* Logo & Heading */}
      <div className="text-center mb-10 animate-fade-in-up">
        <div className="w-20 h-20 rounded-full bg-primary/10 flex items-center justify-center mx-auto mb-6">
          <ChefHat size={40} className="text-primary" strokeWidth={1.5} />
        </div>
        <h1 className="heading-display text-3xl md:text-5xl mb-3">
          Aaj kya khayenge
        </h1>
        <p className="text-body text-lg md:text-xl max-w-md mx-auto">
          Let food decisions be simple again.
        </p>
      </div>

      {/* Name & Email Input Section */}
      <div className="w-full max-w-sm mb-12 animate-fade-in-up animation-delay-200 space-y-4">
        <div>
          <label className="text-sm text-muted-foreground mb-2 block">
            Your Name
          </label>
          <Input
            type="text"
            placeholder="Enter your name"
            value={name}
            onChange={(e) => setName(e.target.value)}
            onKeyPress={handleKeyPress}
            className="h-12 rounded-2xl text-base border-2 border-border focus:border-primary/50 bg-white"
            data-testid="name-input"
          />
        </div>
        <div>
          <label className="text-sm text-muted-foreground mb-2 block">
            Email ID
          </label>
          <Input
            type="email"
            placeholder="Enter your email"
            value={email}
            onChange={handleEmailChange}
            onKeyPress={handleKeyPress}
            className={`h-12 rounded-2xl text-base border-2 bg-white ${emailError ? 'border-destructive' : 'border-border focus:border-primary/50'}`}
            data-testid="email-input"
          />
          {emailError && (
            <p className="text-destructive text-xs mt-1">{emailError}</p>
          )}
        </div>
        <Button
          onClick={handleEnter}
          disabled={isLoading}
          className="w-full h-12 rounded-2xl bg-primary hover:bg-primary/90 shadow-lg shadow-primary/20 text-base"
          data-testid="enter-btn"
        >
          {isLoading ? (
            <RefreshCw size={20} className="animate-spin" />
          ) : (
            <>
              Get Started
              <ArrowRight size={20} className="ml-2" />
            </>
          )}
        </Button>
      </div>

      {/* Benefits Section - Without Icons */}
      <div className="w-full max-w-3xl animate-fade-in-up animation-delay-300">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {benefits.map((benefit, index) => (
            <div
              key={index}
              className="text-center p-6 rounded-3xl bg-white/50 border border-border/30 hover:bg-white hover:shadow-sm transition-all duration-300"
              style={{ animationDelay: `${300 + index * 100}ms` }}
              data-testid={`benefit-${index + 1}`}
            >
              <h3 className="font-semibold text-foreground mb-2">{benefit.title}</h3>
              <p className="text-sm text-muted-foreground leading-relaxed">{benefit.description}</p>
            </div>
          ))}
        </div>
      </div>

      {/* Footer tagline */}
      <p className="text-xs text-muted-foreground/60 mt-12 animate-fade-in animation-delay-400">
        Because food should nourish, not stress.
      </p>
    </div>
  );
};

// First-time User Welcome/Onboarding Screen
const WelcomeOnboarding = ({ onStart }) => {
  return (
    <div className="min-h-screen bg-background flex flex-col items-center justify-center px-6 sm:px-8 animate-fade-in-up" data-testid="welcome-onboarding">
      {/* Chef Hat Icon */}
      <div className="w-20 h-20 sm:w-28 sm:h-28 rounded-full bg-primary/10 flex items-center justify-center mb-8 sm:mb-10">
        <ChefHat size={40} className="text-primary sm:w-14 sm:h-14" strokeWidth={1.5} />
      </div>
      
      {/* Headline */}
      <h1 className="text-3xl sm:text-4xl md:text-5xl font-bold text-foreground text-center mb-4 sm:mb-6 leading-tight" style={{ fontFamily: 'serif' }}>
        Aaj khane mein kya banega?
      </h1>
      
      {/* Subtext - Made more prominent */}
      <p className="text-lg sm:text-xl md:text-2xl text-foreground/80 text-center max-w-md mb-2 sm:mb-3 font-medium">
        We'll help you decide.
      </p>
      <p className="text-sm sm:text-base md:text-lg text-muted-foreground text-center max-w-md mb-10 sm:mb-14">
        The more you use the app, the better your suggestions become.
      </p>
      
      {/* Let's Start Button */}
      <Button
        onClick={onStart}
        className="btn-primary px-8 sm:px-12 py-5 sm:py-7 text-lg sm:text-xl rounded-full shadow-lg shadow-primary/20 hover:shadow-xl hover:shadow-primary/30 transition-all"
        data-testid="lets-start-btn"
      >
        <Sparkles size={20} className="mr-2 sm:mr-3 sm:w-6 sm:h-6" />
        Let's Start
      </Button>
    </div>
  );
};

// Profile Setup Screen - Friendly 3-question onboarding
const ProfileSetup = ({ memberId, onComplete, initialData }) => {
  const [step, setStep] = useState(1);
  const [dietary, setDietary] = useState(initialData?.dietary_type || null);
  const [foodRelationship, setFoodRelationship] = useState(initialData?.food_relationship || null);
  const [cuisines, setCuisines] = useState(initialData?.preferred_cuisines || []);
  const [saving, setSaving] = useState(false);

  const dietOptions = [
    { value: "VEGETARIAN", label: "Vegetarian", desc: "Pure veg, the way I like it" },
    { value: "EGGETARIAN", label: "Egg lover", desc: "Veg + eggs work for me" },
    { value: "NON_VEG", label: "Non-Veg", desc: "I enjoy everything" },
  ];

  const foodRelOptions = [
    { value: "keeping_it_light", label: "Keeping it light", icon: Leaf },
    { value: "balanced", label: "Balanced", icon: HeartHandshake },
    { value: "watching_sugar", label: "Watching sugar", icon: Shield },
    { value: "food_is_joy", label: "Food makes me happy", icon: Smile },
  ];

  const cuisineOptions = [
    { value: "north_indian", label: "North Indian" },
    { value: "south_indian", label: "South Indian" },
    { value: "continental", label: "Continental" },
    { value: "chinese_indo", label: "Indo-Chinese" },
    { value: "chaat", label: "Chaat" },
    { value: "gujarati", label: "Gujarati" },
    { value: "italian", label: "Italian" },
    { value: "mexican", label: "Mexican" },
  ];

  const toggleCuisine = (val) => {
    setCuisines((prev) =>
      prev.includes(val) ? prev.filter((c) => c !== val) : [...prev, val]
    );
  };

  const handleNext = () => {
    if (step === 1 && !dietary) { toast.error("Pick one to continue"); return; }
    if (step === 2 && !foodRelationship) { toast.error("Pick one to continue"); return; }
    if (step < 3) { setStep(step + 1); return; }
    handleSave();
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      await axios.post(`${API}/member/${memberId}/profile`, {
        dietary_type: dietary,
        food_relationship: foodRelationship,
        preferred_cuisines: cuisines,
      });
      onComplete();
    } catch (err) {
      console.error("Profile save error:", err);
      if (err.name !== 'CanceledError') {
        toast.error("Could not save. Please try again.");
        setSaving(false);
      }
    }
  };

  const progressWidth = `${(step / 3) * 100}%`;

  return (
    <div className="min-h-screen bg-background flex flex-col items-center justify-center px-6" data-testid="profile-setup">
      {/* Progress bar */}
      <div className="w-full max-w-md mb-10">
        <div className="h-1 bg-border/40 rounded-full overflow-hidden">
          <div
            className="h-full bg-primary rounded-full transition-all duration-500 ease-out"
            style={{ width: progressWidth }}
            data-testid="profile-progress-bar"
          />
        </div>
        <p className="text-xs text-muted-foreground mt-2 text-right">{step} of 3</p>
      </div>

      {/* Step 1: Dietary */}
      {step === 1 && (
        <div className="w-full max-w-md animate-fade-in-up" data-testid="profile-step-1">
          <h2 className="text-2xl sm:text-3xl font-bold text-foreground mb-2 text-center" style={{ fontFamily: 'serif' }}>
            I prefer...
          </h2>
          <p className="text-muted-foreground text-center mb-10 text-sm">Pick what describes you best</p>
          <div className="space-y-8">
            {dietOptions.map((opt) => (
              <button
                key={opt.value}
                onClick={() => setDietary(opt.value)}
                className={`w-full text-left px-6 py-5 rounded-2xl border-2 transition-all duration-200 ${
                  dietary === opt.value
                    ? "border-primary bg-primary/5 shadow-sm"
                    : "border-border/60 bg-white hover:border-primary/30"
                }`}
                data-testid={`diet-option-${opt.value}`}
              >
                <span className="font-semibold text-foreground">{opt.label}</span>
                <span className="block text-xs text-muted-foreground mt-0.5">{opt.desc}</span>
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Step 2: Food relationship */}
      {step === 2 && (
        <div className="w-full max-w-md animate-fade-in-up" data-testid="profile-step-2">
          <h2 className="text-2xl sm:text-3xl font-bold text-foreground mb-2 text-center" style={{ fontFamily: 'serif' }}>
            My relationship with food
          </h2>
          <p className="text-muted-foreground text-center mb-8 text-sm">This helps us tune your suggestions</p>
          <div className="grid grid-cols-2 gap-3">
            {foodRelOptions.map((opt) => {
              const Icon = opt.icon;
              return (
                <button
                  key={opt.value}
                  onClick={() => setFoodRelationship(opt.value)}
                  className={`flex flex-col items-center gap-2 px-4 py-5 rounded-2xl border-2 transition-all duration-200 ${
                    foodRelationship === opt.value
                      ? "border-primary bg-primary/5 shadow-sm"
                      : "border-border/60 bg-white hover:border-primary/30"
                  }`}
                  data-testid={`food-rel-option-${opt.value}`}
                >
                  <Icon size={24} className="text-primary/70" strokeWidth={1.5} />
                  <span className="font-medium text-sm text-center text-foreground">{opt.label}</span>
                </button>
              );
            })}
          </div>
        </div>
      )}

      {/* Step 3: Cuisines */}
      {step === 3 && (
        <div className="w-full max-w-md animate-fade-in-up" data-testid="profile-step-3">
          <h2 className="text-2xl sm:text-3xl font-bold text-foreground mb-2 text-center" style={{ fontFamily: 'serif' }}>
            Cuisines I love
          </h2>
          <p className="text-muted-foreground text-center mb-8 text-sm">Pick as many as you like (or skip)</p>
          <div className="flex flex-wrap gap-3 justify-center">
            {cuisineOptions.map((opt) => (
              <button
                key={opt.value}
                onClick={() => toggleCuisine(opt.value)}
                className={`px-5 py-2.5 rounded-full border-2 text-sm font-medium transition-all duration-200 ${
                  cuisines.includes(opt.value)
                    ? "border-primary bg-primary text-white shadow-sm"
                    : "border-border/60 bg-white text-foreground hover:border-primary/30"
                }`}
                data-testid={`cuisine-option-${opt.value}`}
              >
                {opt.label}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Navigation buttons */}
      <div className="w-full max-w-md mt-10 flex gap-3">
        {step > 1 && (
          <Button
            variant="outline"
            onClick={() => setStep(step - 1)}
            className="rounded-full px-6 py-5"
            data-testid="profile-back-btn"
          >
            <ArrowLeft size={18} />
          </Button>
        )}
        <Button
          onClick={handleNext}
          disabled={saving}
          className="flex-1 rounded-full py-5 text-base bg-primary hover:bg-primary/90 shadow-lg shadow-primary/20"
          data-testid="profile-next-btn"
        >
          {saving ? (
            <RefreshCw size={18} className="animate-spin" />
          ) : step < 3 ? (
            <>
              Next
              <ArrowRight size={18} className="ml-2" />
            </>
          ) : (
            <>
              <Sparkles size={18} className="mr-2" />
              Done
            </>
          )}
        </Button>
      </div>
    </div>
  );
};

// Personalizing transition screen
const PersonalizingScreen = ({ onDone }) => {
  useEffect(() => {
    const timer = setTimeout(onDone, 2500);
    return () => clearTimeout(timer);
  }, [onDone]);

  return (
    <div className="min-h-screen bg-background flex flex-col items-center justify-center px-6 animate-fade-in" data-testid="personalizing-screen">
      <div className="w-16 h-16 rounded-full bg-primary/10 flex items-center justify-center mb-6 animate-pulse">
        <Sparkles size={28} className="text-primary" />
      </div>
      <h2 className="text-xl sm:text-2xl font-bold text-foreground mb-2 text-center" style={{ fontFamily: 'serif' }}>
        Personalizing KhanaFix for you...
      </h2>
      <p className="text-sm text-muted-foreground text-center">Hang tight, this takes just a moment</p>
    </div>
  );
};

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
    Breakfast: Sunrise,
    breakfast: Sunrise,
    Lunch: Sun,
    lunch: Sun,
    Dinner: Moon,
    dinner: Moon
  };
  const Icon = mealTypeIcons[meal?.primary_meal_type] || Utensils;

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
      data-testid={`meal-card-${meal.primary_meal_type?.toLowerCase()}`}
    >
      <div className="meal-image-container">
        <img 
          src={meal.image_url || "https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=800"}
          alt={meal.meal_name}
          className="meal-image"
          loading="lazy"
        />
        <div className="absolute top-4 left-4 flex gap-2">
          <span className="tag tag-meal-type flex items-center gap-1">
            <Icon size={12} strokeWidth={1.5} />
            {meal.primary_meal_type}
          </span>
          {meal.jain_safe && (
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
            data-testid={`refresh-${meal.primary_meal_type?.toLowerCase()}`}
          >
            <RefreshCw size={16} className={isLoading ? "animate-spin" : ""} strokeWidth={1.5} />
          </button>
        )}
      </div>
      <div className="p-6 md:p-8">
        <div className="flex items-start justify-between gap-4 mb-3">
          <div>
            <h3 className="heading-section text-xl md:text-2xl">{meal.meal_name}</h3>
            <p className="text-muted-foreground text-sm mt-0.5">{meal.components}</p>
          </div>
          <div className="flex items-center gap-1 text-muted-foreground shrink-0">
            <Clock size={14} strokeWidth={1.5} />
            <span className="text-sm">{meal.prep_time_min} min</span>
          </div>
        </div>
        {(meal.calories > 0 || meal.protein > 0) && (
          <div className="flex items-center gap-3 mb-2 text-xs text-muted-foreground" data-testid="meal-card-nutrition">
            {meal.calories > 0 && (
              <span className="flex items-center gap-1">
                <Flame size={12} className="text-orange-400" />
                {meal.calories} kcal
              </span>
            )}
            {meal.protein > 0 && (
              <span className="flex items-center gap-1">
                <span className="w-3 h-3 rounded-full bg-blue-100 text-blue-600 flex items-center justify-center text-[8px] font-bold">P</span>
                {meal.protein}g protein
              </span>
            )}
          </div>
        )}
        <p className="text-body text-sm md:text-base line-clamp-2">{meal.notes}</p>
        {showReason && reason && (
          <p className="mt-4 text-sm text-primary font-medium italic">"{reason}"</p>
        )}
      </div>
    </div>
  );
};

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

// Meal Detail Page Component
const MealDetailPage = ({ meal, onBack, onMakeToday }) => {
  useEffect(() => { window.scrollTo(0, 0); }, []);
  if (!meal) return null;

  return (
    <div className="min-h-[80vh] flex flex-col animate-fade-in-up" data-testid="meal-detail-page">
      {/* Hero Image */}
      <div className="relative h-64 md:h-80 overflow-hidden rounded-b-3xl">
        <img 
          src={meal.image_url || "https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=800"}
          alt={meal.meal_name}
          className="w-full h-full object-cover"
        />
        <div className="absolute inset-0 bg-gradient-to-t from-black/70 via-black/20 to-transparent" />
        
        {/* Back Button */}
        <button
          onClick={onBack}
          className="absolute top-6 left-6 p-3 bg-white/90 backdrop-blur rounded-full shadow-lg hover:bg-white transition-all"
          data-testid="detail-back-btn"
        >
          <ArrowLeft size={20} className="text-foreground" />
        </button>

        {/* Make Today floating button */}
        {onMakeToday && (
          <button
            onClick={onMakeToday}
            className="absolute top-6 right-6 flex items-center gap-1.5 px-4 py-2.5 bg-white/90 backdrop-blur rounded-full shadow-lg hover:bg-white transition-all"
            data-testid="make-today-floating-btn"
          >
            <span className="text-sm font-semibold text-foreground">Add for today</span>
          </button>
        )}

        {/* Tags on image */}
        <div className="absolute bottom-6 left-6 flex gap-2">
          {meal.jain_safe && (
            <span className="bg-accent text-white text-sm px-3 py-1 rounded-full flex items-center gap-1">
              <Leaf size={14} /> Veg
            </span>
          )}
          <span className="bg-white/20 backdrop-blur text-white text-sm px-3 py-1 rounded-full flex items-center gap-1">
            <Clock size={14} /> {meal.prep_time_min} min
          </span>
          <span className="bg-white/20 backdrop-blur text-white text-sm px-3 py-1 rounded-full">
            {meal.complexity}
          </span>
        </div>
      </div>

      {/* Content */}
      <div className="flex-1 p-6 md:p-8 max-w-2xl mx-auto w-full">
        {/* Title */}
        <div className="text-center mb-6">
          <h1 className="heading-display text-3xl md:text-4xl mb-2">{meal.meal_name}</h1>
          <p className="text-primary text-lg font-medium">{meal.components}</p>
        </div>

        {/* Description */}
        <p className="text-body text-center text-lg leading-relaxed mb-8">
          {meal.notes}
        </p>

        {/* Category & Cuisine */}
        <div className="flex justify-center gap-6 text-sm text-muted-foreground mb-8">
          <div className="text-center">
            <p className="font-medium text-foreground">{meal.cuisine}</p>
            <p>Cuisine</p>
          </div>
          <div className="w-px bg-border" />
          <div className="text-center">
            <p className="font-medium text-foreground">{meal.base}</p>
            <p>Base</p>
          </div>
          <div className="w-px bg-border" />
          <div className="text-center">
            <p className="font-medium text-foreground capitalize">{meal.primary_meal_type}</p>
            <p>Meal</p>
          </div>
        </div>

        {/* Nutrition Info */}
        {(meal.calories > 0 || meal.protein > 0) && (
          <div className="bg-muted/30 rounded-2xl p-5 mb-8" data-testid="detail-nutrition">
            <h3 className="text-xs font-semibold text-muted-foreground uppercase tracking-wide mb-3">Nutrition (per serving)</h3>
            <div className="flex justify-center gap-8">
              {meal.calories > 0 && (
                <div className="text-center">
                  <div className="flex items-center justify-center gap-1 mb-1">
                    <Flame size={16} className="text-orange-500" />
                    <span className="text-2xl font-bold text-foreground">{meal.calories}</span>
                  </div>
                  <p className="text-xs text-muted-foreground">kcal</p>
                </div>
              )}
              {meal.protein > 0 && (
                <div className="text-center">
                  <div className="flex items-center justify-center gap-1 mb-1">
                    <span className="w-5 h-5 rounded-full bg-blue-100 text-blue-600 flex items-center justify-center text-xs font-bold">P</span>
                    <span className="text-2xl font-bold text-foreground">{meal.protein}g</span>
                  </div>
                  <p className="text-xs text-muted-foreground">protein</p>
                </div>
              )}
              {meal.diabetic_score > 0 && (
                <div className="text-center">
                  <div className="flex items-center justify-center gap-1 mb-1">
                    <span className="text-2xl font-bold text-foreground">{meal.diabetic_score}</span>
                    <span className="text-sm text-muted-foreground">/5</span>
                  </div>
                  <p className="text-xs text-muted-foreground">diabetic score</p>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Ingredients */}
        {meal.ingredients && meal.ingredients.length > 0 && (
          <div className="mb-8" data-testid="detail-ingredients">
            <h3 className="text-xs font-semibold text-muted-foreground uppercase tracking-wide mb-3">Ingredients</h3>
            <div className="bg-white rounded-xl border border-border/40 divide-y divide-border/20">
              {meal.ingredients.map((item, i) => (
                <div key={i} className="px-4 py-2.5 flex items-start gap-3">
                  <span className="w-5 h-5 rounded-full bg-accent/10 text-accent flex items-center justify-center text-xs font-medium shrink-0 mt-0.5">{i + 1}</span>
                  <span className="text-sm text-foreground">{item}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Steps */}
        {meal.steps && meal.steps.length > 0 && (
          <div className="mb-10" data-testid="detail-steps">
            <h3 className="text-xs font-semibold text-muted-foreground uppercase tracking-wide mb-3">How to Make</h3>
            <div className="space-y-3">
              {meal.steps.map((step, i) => (
                <div key={i} className="flex gap-3">
                  <span className="w-6 h-6 rounded-full bg-primary/10 text-primary flex items-center justify-center text-xs font-bold shrink-0 mt-0.5">{i + 1}</span>
                  <p className="text-sm text-foreground leading-relaxed">{step}</p>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Action Button */}
        <div className="flex justify-center">
          <Button
            className="btn-primary px-8 py-6 text-base rounded-full"
            onClick={onMakeToday}
            data-testid="make-today-btn"
          >
            <Check size={18} className="mr-2" />
            Make This Today
          </Button>
        </div>
      </div>
    </div>
  );
};

// Meal Card Component (simplified - no swipe)
const SwipeCard = ({ meal, onLike, onSkip, isActive, style, reason, isPersonalized, isNewDish, isExploration }) => {
  if (!meal) return null;

  return (
    <div
      className={`absolute inset-0 transition-all duration-300 ${isActive ? 'z-10' : 'z-0'}`}
      style={{
        transform: isActive 
          ? 'scale(1)' 
          : `scale(${0.95 - (style?.index || 0) * 0.02}) translateY(${(style?.index || 0) * 8}px)`,
        opacity: isActive ? 1 : 0.7 - (style?.index || 0) * 0.2,
      }}
      data-testid={`swipe-card-${meal.meal_id || meal.id}`}
    >
      <div className="bg-white rounded-2xl sm:rounded-3xl shadow-xl overflow-hidden h-full border border-border/40 flex flex-col">
        {/* New Dish Badge */}
        {isNewDish && (
          <div className="absolute top-3 left-3 sm:top-4 sm:left-4 z-20 bg-gradient-to-r from-amber-500 to-orange-500 text-white px-2.5 sm:px-3 py-1 rounded-full text-xs font-bold shadow-lg flex items-center gap-1">
            <Sparkles size={12} /> NEW
          </div>
        )}
        
        {/* Exploration Badge */}
        {isExploration && !isNewDish && (
          <div className="absolute top-3 left-3 sm:top-4 sm:left-4 z-20 bg-gradient-to-r from-purple-500 to-pink-500 text-white px-2.5 sm:px-3 py-1 rounded-full text-xs font-bold shadow-lg flex items-center gap-1">
            <Star size={12} /> Try this!
          </div>
        )}
        
        {/* Image - Takes more space on mobile */}
        <div className="relative flex-1 min-h-0 overflow-hidden">
          <img 
            src={meal.image_url || "https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=800"}
            alt={meal.meal_name}
            className="w-full h-full object-cover"
            draggable={false}
          />
          <div className="absolute bottom-0 left-0 right-0 bg-gradient-to-t from-black/60 to-transparent p-3 sm:p-6">
            <div className="flex flex-wrap items-center gap-1.5 sm:gap-2">
              {meal.jain_safe && (
                <span className="bg-accent text-white text-xs px-2 py-0.5 sm:py-1 rounded-full flex items-center gap-1">
                  <Leaf size={10} className="sm:w-3 sm:h-3" /> Veg
                </span>
              )}
              <span className="bg-white/20 text-white text-xs px-2 py-0.5 sm:py-1 rounded-full flex items-center gap-1">
                <Clock size={10} className="sm:w-3 sm:h-3" /> {meal.prep_time_min} min
              </span>
              <span className="bg-white/20 text-white text-xs px-2 py-0.5 sm:py-1 rounded-full">
                {meal.complexity}
              </span>
            </div>
          </div>
        </div>
        
        {/* Content - Compact on mobile */}
        <div className="p-3 sm:p-5 flex flex-col gap-1 sm:gap-2">
          <h3 className="font-semibold text-lg sm:text-xl leading-tight">{meal.meal_name}</h3>
          <p className="text-primary text-xs sm:text-sm font-medium">{meal.components}</p>
          
          {/* Personalized Reason */}
          {reason && (
            <p className="text-xs sm:text-sm flex items-center gap-1">
              {isPersonalized ? (
                <>
                  <Sparkles size={12} className="text-primary" />
                  <span className="text-primary font-medium italic">"{reason}"</span>
                </>
              ) : (
                <span className="text-muted-foreground italic">"{reason}"</span>
              )}
            </p>
          )}
          
          <p className="text-muted-foreground text-xs sm:text-sm line-clamp-1 sm:line-clamp-2">{meal.notes}</p>
          <div className="flex items-center gap-1.5 sm:gap-2 text-xs text-muted-foreground">
            <span className="bg-muted px-2 py-0.5 rounded-full">{meal.cuisine}</span>
            <span className="bg-muted px-2 py-0.5 rounded-full">{meal.base}</span>
            {meal.calories > 0 && (
              <span className="bg-orange-50 text-orange-600 px-2 py-0.5 rounded-full flex items-center gap-1">
                <Flame size={10} /> {meal.calories} kcal
              </span>
            )}
            {meal.protein > 0 && (
              <span className="bg-blue-50 text-blue-600 px-2 py-0.5 rounded-full">{meal.protein}g protein</span>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

// Meal Type Selector Component
// Home Meal Card - Square card with X/✓ or Change button
const HomeMealCard = ({ mealType, meal, isSelected, selectedMeal, onTick, onSkip, onInfo, onChange, loading }) => {
  const mealTypeInfo = {
    breakfast: { label: 'Breakfast', icon: Sunrise },
    lunch: { label: 'Lunch', icon: Sun },
    dinner: { label: 'Dinner', icon: Moon }
  };
  const info = mealTypeInfo[mealType];
  const displayMeal = isSelected ? selectedMeal : meal;

  if (loading) {
    return (
      <div className="mb-6" data-testid={`home-card-${mealType}-loading`}>
        <h2 className="text-lg font-bold text-foreground mb-2.5" style={{ fontFamily: 'Playfair Display, serif' }}>{info.label}</h2>
        <div className="bg-white rounded-2xl border border-border/40 overflow-hidden animate-pulse">
          <div className="w-full aspect-square bg-muted/40 flex items-center justify-center">
            <RefreshCw size={24} className="text-muted-foreground animate-spin" />
          </div>
          <div className="p-4"><div className="h-5 bg-muted/40 rounded w-2/3 mb-2" /><div className="h-4 bg-muted/40 rounded w-1/2" /></div>
        </div>
      </div>
    );
  }

  if (!displayMeal) {
    return (
      <div className="mb-6" data-testid={`home-card-${mealType}-empty`}>
        <h2 className="text-lg font-bold text-foreground mb-2.5" style={{ fontFamily: 'Playfair Display, serif' }}>{info.label}</h2>
        <div className="bg-white rounded-2xl border border-border/40 p-8 flex flex-col items-center justify-center gap-2 text-muted-foreground">
          <info.icon size={24} strokeWidth={1.5} />
          <p className="text-sm">No {info.label.toLowerCase()} options available</p>
        </div>
      </div>
    );
  }

  return (
    <div className="mb-6" data-testid={`home-card-${mealType}`}>
      <h2 className="text-lg font-bold text-foreground mb-2.5" style={{ fontFamily: 'Playfair Display, serif' }}>{info.label}</h2>
      <div className={`bg-white rounded-2xl border-2 overflow-hidden relative transition-colors ${isSelected ? 'border-green-500/60' : 'border-border/40'}`}>
        {/* Info icon */}
        <button
          onClick={() => onInfo(displayMeal)}
          className="absolute top-3 right-3 z-10 w-8 h-8 rounded-full bg-black/40 backdrop-blur-md flex items-center justify-center hover:bg-black/60 transition-all"
          data-testid={`info-${mealType}-btn`}
        >
          <Info size={16} className="text-white" />
        </button>

        {/* Green tick badge for selected */}
        {isSelected && (
          <div className="absolute top-3 left-3 z-10 w-8 h-8 rounded-full bg-green-600 flex items-center justify-center" data-testid={`selected-badge-${mealType}`}>
            <Check size={18} className="text-white" strokeWidth={3} />
          </div>
        )}

        {/* Square image - tap opens detail */}
        <img
          src={displayMeal.image_url || "https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=800"}
          alt={displayMeal.meal_name}
          className="w-full aspect-[4/3] object-cover cursor-pointer"
          loading="lazy"
          onClick={() => onInfo(displayMeal)}
          data-testid={`image-${mealType}`}
        />

        {/* Info section */}
        <div className="px-4 py-3">
          <h3 className="text-base font-semibold text-foreground truncate" style={{ fontFamily: 'Playfair Display, serif' }}>
            {displayMeal.meal_name}
          </h3>
          <div className="flex items-center gap-3 mt-1.5 text-xs text-muted-foreground">
            {displayMeal.calories > 0 && (
              <span className="flex items-center gap-1"><Flame size={12} className="text-orange-500" />{displayMeal.calories} kcal</span>
            )}
            {displayMeal.protein > 0 && (
              <span className="flex items-center gap-1"><span className="w-3.5 h-3.5 rounded-full bg-blue-100 text-blue-600 flex items-center justify-center text-[8px] font-bold">P</span>{displayMeal.protein}g</span>
            )}
            {displayMeal.prep_time_min > 0 && (
              <span className="flex items-center gap-1"><Clock size={12} />{displayMeal.prep_time_min} min</span>
            )}
          </div>
        </div>
      </div>

      {/* Action buttons */}
      {isSelected ? (
        <div className="flex justify-center mt-3">
          <button
            onClick={onChange}
            className="flex items-center gap-2 px-6 py-2.5 rounded-full border-2 border-border/60 bg-white text-sm font-semibold text-muted-foreground hover:border-primary/40 hover:text-primary transition-all"
            data-testid={`change-${mealType}-btn`}
          >
            <RefreshCw size={14} />
            Change
          </button>
        </div>
      ) : (
        <div className="flex justify-center gap-5 mt-3">
          <button
            onClick={onSkip}
            className="w-14 h-14 rounded-full border-2 border-border/60 bg-white flex items-center justify-center hover:border-red-400 hover:bg-red-50 transition-all"
            data-testid={`skip-${mealType}-btn`}
          >
            <X size={24} className="text-red-400" />
          </button>
          <button
            onClick={onTick}
            className="w-14 h-14 rounded-full border-2 border-green-300 bg-green-50 flex items-center justify-center hover:border-green-500 hover:bg-green-100 transition-all"
            data-testid={`tick-${mealType}-btn`}
          >
            <Check size={24} className="text-green-600" strokeWidth={2.5} />
          </button>
        </div>
      )}
    </div>
  );
};

// Meal Display Section - read-only, shows selected meals at top
const MealDisplaySection = ({ todaysMeals, activeTab, dayLabel }) => {
  const hasAny = todaysMeals?.breakfast || todaysMeals?.lunch || todaysMeals?.dinner;
  if (!hasAny) return null;

  const slots = [
    { key: "breakfast", label: "Breakfast", emoji: "\u{1F305}" },
    { key: "lunch", label: "Lunch", emoji: "\u{2600}\u{FE0F}" },
    { key: "dinner", label: "Dinner", emoji: "\u{1F319}" },
  ];

  const displaySlots = [
    { key: "breakfast", label: "Breakfast", icon: Sunrise },
    { key: "lunch", label: "Lunch", icon: Sun },
    { key: "dinner", label: "Dinner", icon: Moon },
  ];

  const totalCal = (todaysMeals.breakfast?.calories || 0) + (todaysMeals.lunch?.calories || 0) + (todaysMeals.dinner?.calories || 0);
  const totalPro = (todaysMeals.breakfast?.protein || 0) + (todaysMeals.lunch?.protein || 0) + (todaysMeals.dinner?.protein || 0);

  const handleShare = () => {
    const label = dayLabel || "Today's";
    let text = `\u{1F37D} ${label} Meal Plan\n\n`;
    slots.forEach(({ key, label: slotLabel, emoji }) => {
      const meal = todaysMeals[key];
      if (meal) {
        text += `${emoji} ${slotLabel}: ${meal.meal_name}`;
        if (meal.calories > 0) text += ` (${meal.calories} kcal)`;
        text += `\n`;
      }
    });
    if (totalCal > 0) text += `\nTotal: ~${totalCal} kcal | ~${totalPro}g protein`;
    text += `\n\nPlanned with KhanaFix`;
    const url = `https://wa.me/?text=${encodeURIComponent(text)}`;
    window.open(url, '_blank');
  };

  return (
    <div className="bg-white rounded-2xl border border-border/40 overflow-hidden mb-6" data-testid="meal-display-section">
      <div className="bg-green-50 px-4 py-2.5 flex items-center justify-between border-b border-green-100">
        <div className="flex items-center gap-2">
          <Sparkles size={14} className="text-green-600" />
          <span className="text-xs font-semibold text-green-700">{dayLabel || "Today's"} Meal Plan</span>
        </div>
        <button
          onClick={handleShare}
          className="flex items-center gap-1.5 px-3 py-1 rounded-full bg-green-600 hover:bg-green-700 text-white text-[11px] font-semibold transition-all"
          data-testid="share-whatsapp-btn"
        >
          <Share2 size={12} />
          Share
        </button>
      </div>
      <div className="divide-y divide-border/20">
        {displaySlots.map(({ key, label, icon: SlotIcon }) => {
          const meal = todaysMeals[key];
          if (meal) {
            return (
              <div key={key} className="flex items-center gap-3 px-4 py-2.5" data-testid={`display-${key}`}>
                <img src={meal.image_url || meal.meal_image} alt={meal.meal_name} className="w-10 h-10 rounded-lg object-cover shrink-0" />
                <div className="flex-1 min-w-0">
                  <p className="font-medium text-sm text-foreground truncate">{meal.meal_name}</p>
                  <div className="flex items-center gap-2 mt-0.5 text-[10px] text-muted-foreground">
                    <span>{label}</span>
                    {meal.calories > 0 && (
                      <span className="flex items-center gap-0.5 text-orange-500 font-medium"><Flame size={8} />{meal.calories} kcal</span>
                    )}
                    {meal.protein > 0 && (
                      <span className="text-blue-500 font-medium">{meal.protein}g protein</span>
                    )}
                  </div>
                </div>
              </div>
            );
          }
          return (
            <div key={key} className="flex items-center gap-3 px-4 py-2.5 opacity-40" data-testid={`display-${key}-empty`}>
              <div className="w-10 h-10 rounded-lg bg-muted/40 flex items-center justify-center shrink-0">
                <SlotIcon size={16} className="text-muted-foreground" strokeWidth={1.5} />
              </div>
              <span className="text-xs text-muted-foreground">{label} — not yet picked</span>
            </div>
          );
        })}
      </div>
      {totalCal > 0 && (
        <div className="px-4 py-2 bg-muted/20 flex items-center justify-center gap-4 text-xs border-t border-border/20" data-testid="display-totals">
          <span className="flex items-center gap-1 text-orange-600 font-medium"><Flame size={11} />~{totalCal} kcal</span>
          <span className="text-border">|</span>
          <span className="text-blue-600 font-medium">~{totalPro}g protein</span>
        </div>
      )}
    </div>
  );
};

// Helper to get tab labels for 3-day planning
const getDayTabLabels = () => {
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

// Day Tabs Component
const DayTabs = ({ activeTab, onTabChange }) => {
  const tabs = getDayTabLabels();
  return (
    <div className="flex gap-2.5 overflow-x-auto pb-2 mb-4 no-scrollbar" data-testid="day-tabs">
      {tabs.map((tab) => (
        <button
          key={tab.key}
          onClick={() => onTabChange(tab.key)}
          className={`whitespace-nowrap rounded-full px-5 py-2.5 text-sm font-semibold transition-colors flex-shrink-0 ${
            activeTab === tab.key
              ? 'bg-primary text-white shadow-md shadow-primary/30'
              : 'bg-muted/40 text-muted-foreground hover:bg-muted/70'
          }`}
          data-testid={`tab-${tab.key}`}
        >
          {tab.key === 'history' && <History size={14} className="inline mr-1.5 -mt-0.5" />}
          {tab.label}
        </button>
      ))}
    </div>
  );
};

// Future Day Placeholder (Tomorrow / Day After)
const FutureDayPlaceholder = ({ dayLabel }) => {
  return (
    <div className="text-center py-16 px-6" data-testid="future-day-placeholder">
      <div className="w-16 h-16 rounded-full bg-primary/10 flex items-center justify-center mx-auto mb-5">
        <Calendar size={28} className="text-primary" strokeWidth={1.5} />
      </div>
      <h3 className="text-lg font-bold text-foreground mb-2" style={{ fontFamily: 'Playfair Display, serif' }}>
        Plan for {dayLabel}
      </h3>
      <p className="text-sm text-muted-foreground max-w-xs mx-auto">
        Recommendations will appear here in Phase 2. For now, focus on today's meals!
      </p>
    </div>
  );
};

// History Tab Placeholder
const HistoryTabContent = () => {
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const userEmail = localStorage.getItem("userEmail");

  useEffect(() => {
    const fetchHistory = async () => {
      if (!userEmail) { setLoading(false); return; }
      try {
        const response = await axios.get(`${API}/history/${userEmail}`);
        // Show only last 7 days
        setHistory((response.data || []).slice(0, 7));
      } catch (e) {
        console.error("Error fetching history:", e);
      } finally {
        setLoading(false);
      }
    };
    fetchHistory();
  }, [userEmail]);

  if (loading) {
    return (
      <div className="flex justify-center py-16" data-testid="history-tab-loading">
        <RefreshCw size={24} className="animate-spin text-primary" />
      </div>
    );
  }

  if (history.length === 0) {
    return (
      <div className="text-center py-16 px-6" data-testid="history-tab-empty">
        <div className="w-16 h-16 rounded-full bg-primary/10 flex items-center justify-center mx-auto mb-5">
          <History size={28} className="text-primary" strokeWidth={1.5} />
        </div>
        <h3 className="text-lg font-bold text-foreground mb-2" style={{ fontFamily: 'Playfair Display, serif' }}>
          No history yet
        </h3>
        <p className="text-sm text-muted-foreground">Your past meal selections will appear here.</p>
      </div>
    );
  }

  return (
    <div data-testid="history-tab-content">
      <h3 className="text-lg font-bold text-foreground mb-4" style={{ fontFamily: 'Playfair Display, serif' }}>
        Recent Meals
      </h3>
      {history.map((dayGroup, idx) => (
        <div key={dayGroup.date || idx} className="mb-5">
          <p className="text-xs font-semibold uppercase tracking-wide text-primary/70 mb-2">
            {dayGroup.date === new Date().toISOString().split('T')[0] ? 'Today' :
             dayGroup.date === (() => { const d = new Date(); d.setDate(d.getDate()-1); return d.toISOString().split('T')[0]; })() ? 'Yesterday' :
             new Date(dayGroup.date).toLocaleDateString('en-IN', { weekday: 'long', day: 'numeric', month: 'short' })}
          </p>
          {(dayGroup.meals || []).map((meal, mIdx) => (
            <div key={mIdx} className="flex items-center gap-3 py-3 border-b border-border/30 last:border-0">
              <img
                src={meal.meal_image || `${API}/images/${(meal.meal_name || '').toLowerCase().replace(/\s+/g, '_')}.jpg`}
                alt={meal.meal_name}
                className="w-11 h-11 rounded-xl object-cover bg-muted"
                onError={(e) => { e.target.style.display = 'none'; }}
              />
              <div className="flex-1 min-w-0">
                <p className="text-[10px] font-bold uppercase tracking-wide text-primary/70">{meal.meal_type}</p>
                <p className="text-sm font-semibold text-foreground truncate">{meal.meal_name}</p>
              </div>
            </div>
          ))}
        </div>
      ))}
      <Link to="/history" className="block text-center text-sm font-semibold text-primary py-3 mt-2" data-testid="see-all-history">
        See all history &rarr;
      </Link>
    </div>
  );
};

// Home Page Content - shows greeting, banner, meal display, and 3 meal cards
const HomeContent = ({ userName, todaysMeals, topPicks, loadingStates, onTick, onSkip, onInfo, onChange, activeTab, onTabChange }) => {
  const greeting = getGreeting();
  const GreetingIcon = greeting.icon;
  const tabs = getDayTabLabels();

  useEffect(() => { window.scrollTo(0, 0); }, [activeTab]);

  // Get heading text based on active tab
  const getTabHeading = () => {
    if (activeTab === 'today') return { sub: getDayOfWeek(), main: `${greeting.text}${userName ? `, ${userName}` : ''}` };
    if (activeTab === 'history') return { sub: 'Your Journey', main: 'Meal History' };
    const tabInfo = tabs.find(t => t.key === activeTab);
    return { sub: `Planning for ${tabInfo?.label || ''}`, main: 'What about next?' };
  };

  const heading = getTabHeading();

  return (
    <div className="px-5 py-6 pb-24 max-w-md mx-auto" data-testid="home-content">
      {/* Header */}
      <div className="flex items-center gap-3 mb-5 animate-fade-in-up">
        <div className="w-10 h-10 rounded-full bg-primary/10 flex items-center justify-center shrink-0">
          <GreetingIcon size={20} className="text-primary" strokeWidth={1.5} />
        </div>
        <div>
          <p className="text-[10px] font-semibold uppercase tracking-[2px] text-primary/70">{heading.sub}</p>
          <h1 className="text-xl font-bold text-foreground" style={{ fontFamily: 'Playfair Display, serif' }}>
            {heading.main}
          </h1>
        </div>
      </div>

      {/* Day Tabs */}
      <DayTabs activeTab={activeTab} onTabChange={onTabChange} />

      {/* Today Tab Content */}
      {activeTab === 'today' && (
        <>
          {/* Banner */}
          <div className="flex items-center gap-3 bg-white border border-border/40 rounded-2xl px-4 py-3 mb-5 animate-fade-in-up" data-testid="reco-banner">
            <div className="w-8 h-8 rounded-full bg-primary/10 flex items-center justify-center shrink-0">
              <Sparkles size={14} className="text-primary" />
            </div>
            <p className="text-xs text-foreground/70"><span className="font-semibold text-foreground">Today's picks, just for you.</span></p>
          </div>

          {/* Meal Display Section */}
          <MealDisplaySection todaysMeals={todaysMeals} activeTab={activeTab} dayLabel="Today's" />

          {/* 3 Meal Cards */}
          <div className="animate-fade-in-up" style={{ animationDelay: '100ms' }}>
            {['breakfast', 'lunch', 'dinner'].map((type) => (
              <HomeMealCard
                key={type}
                mealType={type}
                meal={topPicks[type]}
                isSelected={!!todaysMeals[type]}
                selectedMeal={todaysMeals[type]}
                onTick={() => onTick(type)}
                onSkip={() => onSkip(type)}
                onInfo={(m) => onInfo(m, type)}
                onChange={() => onChange(type)}
                loading={loadingStates[type]}
              />
            ))}
          </div>
        </>
      )}

      {/* Tomorrow / Day After Tab Content */}
      {(activeTab === 'tomorrow' || activeTab === 'dayAfter') && (
        <>
          {/* Banner */}
          <div className="flex items-center gap-3 bg-white border border-border/40 rounded-2xl px-4 py-3 mb-5 animate-fade-in-up" data-testid="reco-banner">
            <div className="w-8 h-8 rounded-full bg-primary/10 flex items-center justify-center shrink-0">
              <Sparkles size={14} className="text-primary" />
            </div>
            <p className="text-xs text-foreground/70"><span className="font-semibold text-foreground">Picks for {tabs.find(t => t.key === activeTab)?.label}.</span></p>
          </div>

          {/* Meal Display Section */}
          <MealDisplaySection todaysMeals={todaysMeals} activeTab={activeTab} dayLabel={tabs.find(t => t.key === activeTab)?.label + "'s"} />

          {/* 3 Meal Cards */}
          <div className="animate-fade-in-up" style={{ animationDelay: '100ms' }}>
            {['breakfast', 'lunch', 'dinner'].map((type) => (
              <HomeMealCard
                key={type}
                mealType={type}
                meal={topPicks[type]}
                isSelected={!!todaysMeals[type]}
                selectedMeal={todaysMeals[type]}
                onTick={() => onTick(type)}
                onSkip={() => onSkip(type)}
                onInfo={(m) => onInfo(m, type)}
                onChange={() => onChange(type)}
                loading={loadingStates[type]}
              />
            ))}
          </div>
        </>
      )}

      {/* History Tab */}
      {activeTab === 'history' && (
        <HistoryTabContent />
      )}
    </div>
  );
};

const MealTypeSelector = ({ onSelect, userName, todaysMeals }) => {
  const greeting = getGreeting();
  const GreetingIcon = greeting.icon;
  
  // Learning banner state - show for first 7 days, dismissible
  const [showLearningBanner, setShowLearningBanner] = useState(() => {
    // Check if user dismissed the banner
    const dismissed = localStorage.getItem("learningBannerDismissed");
    if (dismissed === "true") return false;
    
    // Check how long user has been using the app
    const signupDate = localStorage.getItem("userSignupDate");
    if (!signupDate) {
      // First time - set signup date
      localStorage.setItem("userSignupDate", new Date().toISOString());
      return true;
    }
    
    // Calculate days since signup
    const daysSinceSignup = Math.floor(
      (new Date() - new Date(signupDate)) / (1000 * 60 * 60 * 24)
    );
    
    // Show banner only for first 7 days
    return daysSinceSignup <= 7;
  });

  const dismissLearningBanner = () => {
    setShowLearningBanner(false);
    localStorage.setItem("learningBannerDismissed", "true");
  };

  const mealTypes = [
    { 
      type: 'breakfast', 
      label: 'Breakfast', 
      hindi: 'नाश्ता',
      icon: Sunrise, 
      color: 'bg-amber-50 hover:bg-amber-100 border-amber-200',
      selectedColor: 'bg-amber-100 border-amber-300',
      iconColor: 'text-amber-600'
    },
    { 
      type: 'lunch', 
      label: 'Lunch', 
      hindi: 'दोपहर का खाना',
      icon: Sun, 
      color: 'bg-orange-50 hover:bg-orange-100 border-orange-200',
      selectedColor: 'bg-orange-100 border-orange-300',
      iconColor: 'text-orange-600'
    },
    { 
      type: 'dinner', 
      label: 'Dinner', 
      hindi: 'रात का खाना',
      icon: Moon, 
      color: 'bg-indigo-50 hover:bg-indigo-100 border-indigo-200',
      selectedColor: 'bg-indigo-100 border-indigo-300',
      iconColor: 'text-indigo-600'
    },
  ];

  const hasAnySelection = Object.values(todaysMeals || {}).some(m => m);
  const allSelected = todaysMeals?.breakfast && todaysMeals?.lunch && todaysMeals?.dinner;

  return (
    <div className="min-h-[70vh] flex flex-col items-center justify-center px-4 sm:px-6" data-testid="meal-type-selector">
      {/* Header */}
      <div className="text-center mb-8 sm:mb-12 animate-fade-in-up">
        <div className="w-14 h-14 sm:w-16 sm:h-16 rounded-full bg-primary/10 flex items-center justify-center mx-auto mb-4 sm:mb-6">
          <GreetingIcon size={28} className="text-primary sm:w-8 sm:h-8" strokeWidth={1.5} />
        </div>
        <p className="text-caption mb-2 text-xs sm:text-sm">{getDayOfWeek()}</p>
        <h1 className="heading-display text-2xl sm:text-3xl md:text-4xl mb-3 sm:mb-4">
          {greeting.text}{userName ? `, ${userName}` : ''}
        </h1>
        <p className="text-body text-base sm:text-lg max-w-md mx-auto">
          {allSelected
            ? "Your day is sorted. Enjoy your meals!"
            : hasAnySelection 
              ? "Here's your plan for today. Tap to change any meal."
              : "What meal are you thinking about?"
          }
        </p>
      </div>

      {/* Plan Complete Card - Shows when all 3 meals selected */}
      {allSelected && (
        <div className="mb-6 sm:mb-8 w-full max-w-md animate-fade-in-up" data-testid="plan-complete-card">
          <div className="bg-white rounded-2xl shadow-lg border border-accent/30 overflow-hidden">
            <div className="bg-accent/10 px-4 py-3 flex items-center justify-center gap-2">
              <Check size={18} className="text-accent" />
              <span className="font-semibold text-sm text-accent">Today's Plan Complete</span>
            </div>
            <div className="divide-y divide-border/20">
              {[
                { key: "breakfast", label: "Breakfast", icon: Sunrise, iconColor: "text-amber-600" },
                { key: "lunch", label: "Lunch", icon: Sun, iconColor: "text-orange-600" },
                { key: "dinner", label: "Dinner", icon: Moon, iconColor: "text-indigo-600" }
              ].map(({ key, label, icon: MealIcon, iconColor }) => {
                const meal = todaysMeals[key];
                return (
                  <div key={key} className="flex items-center gap-3 px-4 py-3" data-testid={`plan-complete-${key}`}>
                    <img 
                      src={meal.image_url || meal.meal_image} 
                      alt={meal.meal_name}
                      className="w-12 h-12 rounded-lg object-cover shrink-0"
                    />
                    <div className="flex-1 min-w-0">
                      <p className="font-medium text-sm text-foreground truncate">{meal.meal_name}</p>
                      <div className="flex items-center gap-2 mt-0.5">
                        <div className="flex items-center gap-1">
                          <MealIcon size={11} className={iconColor} />
                          <span className="text-xs text-muted-foreground">{label}</span>
                        </div>
                        {meal.calories > 0 && (
                          <span className="text-[10px] text-orange-500 flex items-center gap-0.5">
                            <Flame size={9} /> {meal.calories} kcal
                          </span>
                        )}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
            {/* Daily Total */}
            {(() => {
              const totalCal = (todaysMeals.breakfast?.calories || 0) + (todaysMeals.lunch?.calories || 0) + (todaysMeals.dinner?.calories || 0);
              const totalPro = (todaysMeals.breakfast?.protein || 0) + (todaysMeals.lunch?.protein || 0) + (todaysMeals.dinner?.protein || 0);
              return totalCal > 0 ? (
                <div className="px-4 py-2.5 bg-muted/30 flex items-center justify-center gap-4 text-xs" data-testid="plan-complete-totals">
                  <span className="flex items-center gap-1 text-orange-600 font-medium">
                    <Flame size={12} /> ~{totalCal} kcal
                  </span>
                  <span className="text-border">|</span>
                  <span className="text-blue-600 font-medium">~{totalPro}g protein</span>
                </div>
              ) : null;
            })()}
          </div>
          <p className="text-center text-xs text-muted-foreground mt-3">Tap any meal below to change it</p>
        </div>
      )}

      {/* Today's Plan Summary pills - Only when partially selected */}
      {hasAnySelection && !allSelected && (
        <div className="mb-6 sm:mb-8 text-center animate-fade-in-up w-full max-w-3xl" data-testid="todays-plan">
          <p className="text-xs sm:text-sm text-muted-foreground mb-2 sm:mb-3">Today's Plan</p>
          <div className="flex items-center justify-center gap-2 flex-wrap px-2">
            {Object.entries(todaysMeals).map(([type, meal]) => {
              if (!meal) return null;
              return (
                <span 
                  key={type}
                  className="inline-flex items-center gap-1.5 sm:gap-2 bg-white border border-primary/20 rounded-full px-3 sm:px-4 py-1.5 sm:py-2 text-xs sm:text-sm shadow-sm"
                >
                  {type === 'breakfast' && <Sunrise size={12} className="text-amber-600 sm:w-3.5 sm:h-3.5" />}
                  {type === 'lunch' && <Sun size={12} className="text-orange-600 sm:w-3.5 sm:h-3.5" />}
                  {type === 'dinner' && <Moon size={12} className="text-indigo-600 sm:w-3.5 sm:h-3.5" />}
                  <span className="font-medium">{meal.meal_name}</span>
                </span>
              );
            })}
          </div>
        </div>
      )}

      {/* Learning Banner - Shows for first 7 days */}
      {showLearningBanner && (
        <div className="w-full max-w-md mb-6 sm:mb-8 animate-fade-in-up px-2" style={{ animationDelay: '200ms' }}>
          <div className="relative bg-primary/10 rounded-xl sm:rounded-2xl px-4 sm:px-5 py-3 sm:py-4 flex items-center gap-2 sm:gap-3">
            <div className="w-8 h-8 sm:w-10 sm:h-10 rounded-full bg-primary/20 flex items-center justify-center shrink-0">
              <Sparkles size={16} className="text-primary sm:w-5 sm:h-5" />
            </div>
            <p className="text-xs sm:text-sm text-foreground/80 pr-6">
              <span className="font-medium text-foreground">Every swipe teaches me your taste.</span>
              {" "}The more you use, the better I get!
            </p>
            <button
              onClick={dismissLearningBanner}
              className="absolute top-2 right-2 p-1.5 rounded-full hover:bg-primary/10 transition-colors"
              aria-label="Dismiss"
            >
              <X size={14} className="text-muted-foreground sm:w-4 sm:h-4" />
            </button>
          </div>
        </div>
      )}

      {/* Meal Type Cards - Stack on mobile, row on desktop */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 sm:gap-4 w-full max-w-3xl px-2 sm:px-0">
        {mealTypes.map((item, index) => {
          const Icon = item.icon;
          const selectedMeal = todaysMeals?.[item.type];
          const hasSelection = !!selectedMeal;
          
          return (
            <button
              key={item.type}
              onClick={() => onSelect(item.type)}
              className={`${hasSelection ? item.selectedColor : item.color} border-2 rounded-2xl sm:rounded-3xl p-4 sm:p-6 transition-all duration-300 hover:scale-105 hover:shadow-lg animate-fade-in-up group relative overflow-hidden`}
              style={{ animationDelay: `${index * 100}ms` }}
              data-testid={`select-${item.type}`}
            >
              {/* Selected indicator */}
              {hasSelection && (
                <div className="absolute top-2 right-2 sm:top-3 sm:right-3">
                  <div className="w-5 h-5 sm:w-6 sm:h-6 rounded-full bg-accent flex items-center justify-center">
                    <Check size={12} className="text-white sm:w-3.5 sm:h-3.5" strokeWidth={3} />
                  </div>
                </div>
              )}
              
              <div className={`w-10 h-10 sm:w-12 sm:h-12 rounded-xl sm:rounded-2xl bg-white flex items-center justify-center mx-auto mb-2 sm:mb-3 shadow-sm group-hover:scale-110 transition-transform`}>
                <Icon size={20} className={`${item.iconColor} sm:w-6 sm:h-6`} strokeWidth={1.5} />
              </div>
              <h3 className="heading-section text-base sm:text-lg mb-0.5 sm:mb-1">{item.label}</h3>
              
              {hasSelection ? (
                <div className="mt-1 sm:mt-2" data-testid={`selected-meal-${item.type}`}>
                  <p className="text-foreground font-medium text-xs sm:text-sm">{selectedMeal.meal_name}</p>
                  <p className="text-muted-foreground text-xs hidden sm:block">{selectedMeal.components}</p>
                </div>
              ) : (
                <p className="text-muted-foreground text-xs mt-0.5 sm:mt-1">{item.hindi}</p>
              )}
            </button>
          );
        })}
      </div>
    </div>
  );
};

// Swipe Interface Component
const SwipeInterface = ({ mealType, onBack, onMealSelected }) => {
  const [allMeals, setAllMeals] = useState([]);
  const [displayedMeals, setDisplayedMeals] = useState([]);
  const [mealReasons, setMealReasons] = useState({});
  const [currentIndex, setCurrentIndex] = useState(0);
  const [loading, setLoading] = useState(true);
  const [selectedMeal, setSelectedMeal] = useState(null);
  const [showDetail, setShowDetail] = useState(false);
  const [refreshCount, setRefreshCount] = useState(0);
  const [showGetMore, setShowGetMore] = useState(false);
  const [showNoMore, setShowNoMore] = useState(false);
  const [isPersonalized, setIsPersonalized] = useState(false);
  const mealsPerBatch = 5;
  const maxRefreshes = 1;

  useEffect(() => { window.scrollTo(0, 0); }, []);

  const mealTypeInfo = {
    breakfast: { label: 'Breakfast', icon: Sunrise, color: 'text-amber-600' },
    lunch: { label: 'Lunch', icon: Sun, color: 'text-orange-600' },
    dinner: { label: 'Dinner', icon: Moon, color: 'text-indigo-600' }
  };

  const info = mealTypeInfo[mealType];
  const Icon = info.icon;

  // Helper to save user action
  const saveAction = async (actionType, meal) => {
    const userEmail = localStorage.getItem("userEmail");
    if (!userEmail || !meal) return;

    try {
      await axios.post(`${API}/actions`, {
        user_email: userEmail,
        action_type: actionType,
        meal_id: meal.meal_id || meal.id,
        meal_name: meal.meal_name,
        meal_type: mealType,
        cuisine: meal.cuisine || "",
        base: meal.base || "",
        complexity: meal.complexity || ""
      });
    } catch (error) {
      console.error("Error saving action:", error);
    }
  };

  // Track meals as seen
  const trackSeenMeals = async (meals) => {
    const userEmail = localStorage.getItem("userEmail");
    if (!userEmail || !meals.length) return;

    try {
      await axios.post(`${API}/seen`, {
        user_email: userEmail,
        meal_ids: meals.map(m => m.meal_id || m.id)
      });
    } catch (error) {
      console.error("Error tracking seen meals:", error);
    }
  };

  useEffect(() => {
    let cancelled = false;
    const fetchMeals = async () => {
      try {
        setLoading(true);
        
        const userEmail = localStorage.getItem("userEmail");
        const response = await axios.get(`${API}/meals/personalized`, {
          params: {
            meal_type: mealType,
            user_email: userEmail || undefined
          }
        });
        
        if (cancelled) return;

        const { meals: personalizedMeals, user_has_history, has_new_dishes } = response.data;
        setIsPersonalized(user_has_history || has_new_dishes);
        
        const mealsOnly = personalizedMeals.map(pm => pm.meal);
        const reasons = {};
        personalizedMeals.forEach(pm => {
          reasons[pm.meal.meal_id || pm.meal.id] = {
            reason: pm.reason,
            isPersonalized: pm.is_personalized,
            isNewDish: pm.is_new_dish,
            isExploration: pm.is_exploration,
            score: pm.score
          };
        });
        
        setAllMeals(mealsOnly);
        setMealReasons(reasons);
        const displayMeals = mealsOnly.slice(0, mealsPerBatch);
        setDisplayedMeals(displayMeals);
        
        trackSeenMeals(displayMeals);
      } catch (e) {
        console.error("Error fetching meals:", e);
        if (!cancelled) toast.error("Couldn't load meals");
      } finally {
        if (!cancelled) setLoading(false);
      }
    };
    fetchMeals();
    return () => { cancelled = true; };
  }, [mealType]);

  const handleLike = async () => {
    const likedMeal = displayedMeals[currentIndex];
    
    // Save LIKE action
    await saveAction("like", likedMeal);
    
    setSelectedMeal(likedMeal);
    setShowDetail(true);
  };

  const handleSkip = async () => {
    const skippedMeal = displayedMeals[currentIndex];
    
    // Save SKIP action
    await saveAction("skip", skippedMeal);
    
    if (currentIndex < displayedMeals.length - 1) {
      // Not at last card, just move to next
      setCurrentIndex(prev => prev + 1);
    } else {
      // At last card and skipping - show "Get More" or "No More" screen
      if (refreshCount < maxRefreshes) {
        setShowGetMore(true);
      } else {
        setShowNoMore(true);
      }
    }
  };

  const handleGetMoreRecommendations = () => {
    const startIndex = (refreshCount + 1) * mealsPerBatch;
    const nextMeals = allMeals.slice(startIndex, startIndex + mealsPerBatch);
    
    if (nextMeals.length === 0) {
      setShowGetMore(false);
      setShowNoMore(true);
      return;
    }

    setDisplayedMeals(nextMeals);
    setCurrentIndex(0);
    setRefreshCount(prev => prev + 1);
    setShowGetMore(false);
    
    // Track these new meals as seen
    trackSeenMeals(nextMeals);
    
    toast.success(`Here are ${nextMeals.length} more options!`, {
      icon: <Sparkles size={18} className="text-primary" />
    });
  };

  const handleBackFromDetail = () => {
    setShowDetail(false);
    setSelectedMeal(null);
  };

  const handleMakeToday = async () => {
    if (selectedMeal) {
      // Save SELECT action (strongest signal)
      await saveAction("select", selectedMeal);
      
      onMealSelected(mealType, selectedMeal);
    }
  };

  const remainingRefreshes = maxRefreshes - refreshCount;

  if (loading) {
    return (
      <div className="min-h-[70vh] flex flex-col items-center justify-center" data-testid="swipe-loading">
        <div className="w-16 h-16 rounded-full bg-primary/10 flex items-center justify-center mb-6 animate-pulse">
          <Icon size={32} className={info.color} strokeWidth={1.5} />
        </div>
        <p className="text-muted-foreground">Loading {info.label.toLowerCase()} options...</p>
      </div>
    );
  }

  // Show detail page when a meal is liked
  if (showDetail && selectedMeal) {
    return (
      <MealDetailPage 
        meal={selectedMeal}
        onBack={handleBackFromDetail}
        onMakeToday={handleMakeToday}
      />
    );
  }

  // Show "Get More Recommendations" screen after skipping all 5
  if (showGetMore) {
    return (
      <div className="min-h-[70vh] flex flex-col items-center justify-center px-6 animate-fade-in-up" data-testid="get-more-screen">
        <div className="w-20 h-20 rounded-full bg-secondary flex items-center justify-center mb-6">
          <RefreshCw size={36} className="text-secondary-foreground" strokeWidth={1.5} />
        </div>
        <h2 className="heading-section text-2xl text-center mb-3">Not what you're looking for?</h2>
        <p className="text-body text-center max-w-sm mb-2">
          No worries! Here are 5 more {info.label.toLowerCase()} options for you.
        </p>
        <p className="text-sm text-muted-foreground mb-8">
          This is the last batch
        </p>
        <div className="flex flex-col sm:flex-row gap-4">
          <Button
            variant="outline"
            className="rounded-full px-8"
            onClick={onBack}
            data-testid="back-to-meals-btn"
          >
            <ArrowLeft size={18} className="mr-2" />
            Back to Meals
          </Button>
          <Button
            className="btn-primary px-8"
            onClick={handleGetMoreRecommendations}
            data-testid="get-more-btn"
          >
            <Sparkles size={18} className="mr-2" />
            Show More Options
          </Button>
        </div>
      </div>
    );
  }

  // Show "No More Options" screen - polite regret after 10 skips
  if (showNoMore) {
    return (
      <div className="min-h-[70vh] flex flex-col items-center justify-center px-6 animate-fade-in-up" data-testid="no-more-screen">
        <div className="w-20 h-20 rounded-full bg-muted flex items-center justify-center mb-6">
          <Utensils size={36} className="text-muted-foreground" strokeWidth={1.5} />
        </div>
        <h2 className="heading-section text-2xl text-center mb-3">We're sorry!</h2>
        <p className="text-body text-center max-w-sm mb-4">
          We couldn't find a {info.label.toLowerCase()} that suits your taste today.
        </p>
        <p className="text-sm text-muted-foreground mb-8">
          The more you use the app, the better we'll understand your preferences.
        </p>
        <Button
          variant="outline"
          className="rounded-full px-8"
          onClick={onBack}
          data-testid="back-to-meals-btn"
        >
          <ArrowLeft size={18} className="mr-2" />
          Back to Meals
        </Button>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex flex-col items-center px-4 sm:px-6 py-4 sm:py-6" data-testid="swipe-interface">
      {/* Header */}
      <div className="flex items-center justify-between mb-3 sm:mb-4 w-full max-w-md">
        <button
          onClick={onBack}
          className="flex items-center gap-1 sm:gap-2 text-muted-foreground hover:text-foreground transition-colors"
          data-testid="back-btn"
        >
          <ArrowLeft size={18} />
          <span className="text-sm sm:text-base">Back</span>
        </button>
        <div className="flex items-center gap-1.5 sm:gap-2">
          <Icon size={18} className={info.color} />
          <span className="font-medium text-sm sm:text-base">{info.label}</span>
          {isPersonalized && (
            <span className="bg-primary/10 text-primary text-xs px-2 py-0.5 rounded-full flex items-center gap-1">
              <Sparkles size={10} />
              For you
            </span>
          )}
        </div>
        <div className="text-xs sm:text-sm text-muted-foreground">
          {currentIndex + 1} / {displayedMeals.length}
        </div>
      </div>

      {/* Swipe Area - Properly centered */}
      <div 
        className="relative flex-1 w-full max-w-md flex items-start justify-center"
        style={{ maxHeight: '480px', minHeight: '380px' }}
      >
        {displayedMeals.map((meal, index) => {
          const mealId = meal.meal_id || meal.id;
          const mealInfo = mealReasons[mealId] || {};
          return (
            <SwipeCard
              key={meal.id}
              meal={meal}
              isActive={index === currentIndex}
              onLike={handleLike}
              onSkip={handleSkip}
              style={{ index: index - currentIndex }}
              reason={mealInfo.reason}
              isPersonalized={mealInfo.isPersonalized}
              isNewDish={mealInfo.isNewDish}
              isExploration={mealInfo.isExploration}
            />
          );
        })}
      </div>

      {/* Action Buttons - Cross to reject, Tick to select */}
      <div className="flex items-center justify-center gap-6 sm:gap-8 mt-4 sm:mt-6">
        <button
          onClick={handleSkip}
          className="w-14 h-14 sm:w-16 sm:h-16 rounded-full bg-white border-2 border-destructive/30 flex items-center justify-center shadow-lg hover:scale-110 hover:border-destructive hover:bg-destructive/5 transition-all"
          data-testid="skip-btn"
        >
          <X size={24} className="text-destructive sm:w-7 sm:h-7" />
        </button>
        <button
          onClick={handleLike}
          className="w-14 h-14 sm:w-16 sm:h-16 rounded-full bg-primary flex items-center justify-center shadow-lg shadow-primary/30 hover:scale-110 transition-all"
          data-testid="like-btn"
        >
          <Check size={24} className="text-white sm:w-7 sm:h-7" strokeWidth={3} />
        </button>
      </div>

      {/* Hint */}
      <p className="text-center text-xs sm:text-sm text-muted-foreground mt-3 sm:mt-6">
        ✗ Skip · ✓ Select
      </p>
    </div>
  );
};

// Home Page with Tinder-style flow
const HomePage = () => {
  const location = useLocation();
  const [userName, setUserName] = useState(() => localStorage.getItem("userName") || "");
  const [userEmail, setUserEmail] = useState(() => localStorage.getItem("userEmail") || "");
  const [selectedMealType, setSelectedMealType] = useState(null);
  const [isLoggedIn, setIsLoggedIn] = useState(() => !!localStorage.getItem("userName") && !!localStorage.getItem("userEmail"));
  const [activeTab, setActiveTab] = useState('today');
  const [showWelcomeOnboarding, setShowWelcomeOnboarding] = useState(false);
  const [showProfileSetup, setShowProfileSetup] = useState(false);
  const [showPersonalizing, setShowPersonalizing] = useState(false);
  const [memberId, setMemberId] = useState(() => localStorage.getItem("memberId") || "");
  const [preferencesAlreadyDone, setPreferencesAlreadyDone] = useState(false);

  // Multi-day planned meals keyed by date string (e.g. "2026-04-09")
  const emptyDay = { breakfast: null, lunch: null, dinner: null };
  const tabs = getDayTabLabels();
  const getDateForTab = useCallback((tab) => {
    const t = tabs.find(t => t.key === tab);
    return t?.dateStr;
  }, []);

  const [plannedMeals, setPlannedMeals] = useState(() => {
    const saved = localStorage.getItem("mealPlans");
    const plans = saved ? JSON.parse(saved) : {};
    // Migrate old todaysMeals if present
    const oldMeals = localStorage.getItem("todaysMeals");
    const oldDate = localStorage.getItem("todaysMealsDate");
    if (oldMeals && oldDate) {
      const todayStr = new Date().toISOString().split('T')[0];
      const oldDateObj = new Date(oldDate);
      const oldDateStr = oldDateObj.toISOString().split('T')[0];
      if (oldDateStr === todayStr && !plans[todayStr]) {
        plans[todayStr] = JSON.parse(oldMeals);
      }
      localStorage.removeItem("todaysMeals");
      localStorage.removeItem("todaysMealsDate");
    }
    // Clean up past dates (before today)
    const todayStr = new Date().toISOString().split('T')[0];
    Object.keys(plans).forEach(d => { if (d < todayStr) delete plans[d]; });
    return plans;
  });

  // Helper to get meals for current active tab
  const activeDate = getDateForTab(activeTab);
  const activeMeals = plannedMeals[activeDate] || emptyDay;

  // Persist to localStorage whenever plannedMeals changes
  useEffect(() => {
    localStorage.setItem("mealPlans", JSON.stringify(plannedMeals));
  }, [plannedMeals]);

  // Reset selectedMealType when navigating to home via logo/nav
  useEffect(() => {
    if (location.pathname === "/" && location.key !== "default") {
      setSelectedMealType(null);
    }
  }, [location]);

  const handleEnter = (name, email, userData) => {
    setUserName(name);
    setUserEmail(email);
    setIsLoggedIn(true);

    // Store member_id from login response
    if (userData?.member_id) {
      setMemberId(userData.member_id);
      localStorage.setItem("memberId", userData.member_id);
    }

    // Track if profile was already completed
    if (userData?.preferences_completed) {
      setPreferencesAlreadyDone(true);
    }

    const hasSeenWelcome = localStorage.getItem("hasSeenWelcome");
    if (!hasSeenWelcome) {
      // New user: show welcome first, then profile setup
      setShowWelcomeOnboarding(true);
    } else if (!userData?.preferences_completed) {
      // Returning user who hasn't completed profile
      setShowProfileSetup(true);
    }
  };

  const handleWelcomeComplete = () => {
    localStorage.setItem("hasSeenWelcome", "true");
    setShowWelcomeOnboarding(false);
    // After welcome, show profile setup only if not already completed
    if (!preferencesAlreadyDone) {
      setShowProfileSetup(true);
    }
  };

  const handleProfileComplete = () => {
    setShowProfileSetup(false);
    setShowPersonalizing(true);
  };

  const handlePersonalizingDone = useCallback(() => {
    setShowPersonalizing(false);
  }, []);

  const handleLogout = () => {
    localStorage.removeItem("userName");
    localStorage.removeItem("userEmail");
    localStorage.removeItem("userId");
    localStorage.removeItem("memberId");
    localStorage.removeItem("mealPlans");
    setUserName("");
    setUserEmail("");
    setIsLoggedIn(false);
    setMemberId("");
    setSelectedMealType(null);
    setShowWelcomeOnboarding(false);
    setShowProfileSetup(false);
    setShowPersonalizing(false);
    setPlannedMeals({});
  };

  const handleMealSelected = async (mealType, meal) => {
    // Update planned meals for the active date
    const dateStr = activeDate;
    if (!dateStr) return;
    setPlannedMeals(prev => ({
      ...prev,
      [dateStr]: { ...(prev[dateStr] || emptyDay), [mealType]: meal }
    }));
    setSelectedMealType(null);
    setDetailMeal(null);
    setDetailMealType(null);

    // Save to history in backend
    const email = localStorage.getItem("userEmail");
    if (email) {
      try {
        await axios.post(`${API}/history`, {
          user_email: email,
          meal_type: mealType,
          meal_id: meal.meal_id || meal.id,
          meal_name: meal.meal_name,
          meal_image: meal.image_url,
          date: dateStr
        });
      } catch (error) {
        console.error("Error saving to history:", error);
      }
    }

    // Dynamic toast based on which day
    const dayLabel = activeTab === 'today' ? "today's" : tabs.find(t => t.key === activeTab)?.label + "'s";
    toast.success(`${meal.meal_name} added to ${dayLabel} plan!`, {
      icon: <Check className="text-accent" size={18} />
    });
  };

  // Date-keyed top picks and loading states
  const [topPicksByDate, setTopPicksByDate] = useState({});
  const [loadingByDate, setLoadingByDate] = useState({});
  const fetchedDates = useRef(new Set());

  const fetchPicksForDate = useCallback(async (dateStr) => {
    if (!dateStr || fetchedDates.current.has(dateStr)) return;
    fetchedDates.current.add(dateStr);

    const email = localStorage.getItem("userEmail");
    const savedPlans = JSON.parse(localStorage.getItem("mealPlans") || "{}");
    const dayMeals = savedPlans[dateStr] || {};
    const types = ['breakfast', 'lunch', 'dinner'];

    // Skip already-selected meal types
    const toFetch = types.filter(t => !dayMeals[t]);
    types.forEach(t => {
      if (dayMeals[t]) setLoadingByDate(prev => ({ ...prev, [dateStr]: { ...(prev[dateStr] || {}), [t]: false } }));
    });

    if (toFetch.length === 0) return;

    // Collect meal IDs from OTHER days (selected + previously fetched top picks) to exclude
    const excludeIds = new Set();
    Object.entries(savedPlans).forEach(([d, dayPlan]) => {
      if (d !== dateStr) {
        Object.values(dayPlan || {}).forEach(m => {
          if (m) excludeIds.add(m.meal_id || m.id);
        });
      }
    });
    // Also exclude top picks already shown on other dates
    Object.entries(topPicksByDate).forEach(([d, picks]) => {
      if (d !== dateStr) {
        Object.values(picks || {}).forEach(m => {
          if (m) excludeIds.add(m.meal_id || m.id);
        });
      }
    });
    const excludeParam = excludeIds.size > 0 ? [...excludeIds].join(',') : undefined;

    // Set loading
    toFetch.forEach(t => setLoadingByDate(prev => ({ ...prev, [dateStr]: { ...(prev[dateStr] || {}), [t]: true } })));

    // Fetch all in parallel
    const results = await Promise.allSettled(
      toFetch.map(type =>
        axios.get(`${API}/meals/personalized`, {
          params: { meal_type: type, user_email: email || undefined, exclude_meal_ids: excludeParam }
        }).then(res => ({ type, meals: res.data.meals.map(pm => pm.meal) }))
      )
    );

    // Deduplicate within this date's picks
    const usedIds = new Set([...excludeIds]);
    // Also add this date's already-selected meals
    Object.values(dayMeals || {}).forEach(m => {
      if (m) usedIds.add(m.meal_id || m.id);
    });

    results.forEach(r => {
      if (r.status === 'fulfilled') {
        const { type, meals } = r.value;
        const pick = meals.find(m => !usedIds.has(m.meal_id || m.id)) || meals[0];
        if (pick) {
          usedIds.add(pick.meal_id || pick.id);
          setTopPicksByDate(prev => ({ ...prev, [dateStr]: { ...(prev[dateStr] || {}), [type]: pick } }));
        }
      }
      const type = r.status === 'fulfilled' ? r.value.type : null;
      if (type) setLoadingByDate(prev => ({ ...prev, [dateStr]: { ...(prev[dateStr] || {}), [type]: false } }));
    });

    toFetch.forEach(t => setLoadingByDate(prev => ({ ...prev, [dateStr]: { ...(prev[dateStr] || {}), [t]: false } })));
  }, [topPicksByDate]);

  // Auto-fetch today on login
  useEffect(() => {
    if (isLoggedIn) {
      const todayStr = new Date().toISOString().split('T')[0];
      fetchPicksForDate(todayStr);
    }
  }, [isLoggedIn, fetchPicksForDate]);

  // Lazy-fetch when user switches to a future day tab
  useEffect(() => {
    if (activeTab !== 'today' && activeTab !== 'history' && activeDate) {
      fetchPicksForDate(activeDate);
    }
  }, [activeTab, activeDate, fetchPicksForDate]);

  // Refresh picks when coming back from profile edit
  useEffect(() => {
    if (location.state?.refreshPicks) {
      // Clear all fetched dates so they re-fetch with new preferences
      fetchedDates.current.clear();
      setTopPicksByDate({});
      fetchPicksForDate(new Date().toISOString().split('T')[0]);
      window.history.replaceState({}, '');
    }
  }, [location.state, fetchPicksForDate]);

  // Derived state for the active tab
  const activeTopPicks = topPicksByDate[activeDate] || {};
  const activeLoading = loadingByDate[activeDate] || { breakfast: true, lunch: true, dinner: true };

  // Tick = add top pick to plan
  const handleTick = async (mealType) => {
    const meal = activeTopPicks[mealType];
    if (!meal) return;
    const userEmail = localStorage.getItem("userEmail");
    if (userEmail) {
      try {
        await axios.post(`${API}/actions`, {
          user_email: userEmail, action_type: "select",
          meal_id: meal.meal_id || meal.id, meal_name: meal.meal_name,
          meal_type: mealType, cuisine: meal.cuisine || "", base: meal.base || "", complexity: meal.complexity || ""
        });
      } catch (e) { /* silent */ }
    }
    handleMealSelected(mealType, meal);
  };

  // Skip = open Meal Selection Page
  const handleSkip = (mealType) => {
    setSelectedMealType(mealType);
  };

  // Info = show meal detail from home
  const [detailMeal, setDetailMeal] = useState(null);
  const [detailMealType, setDetailMealType] = useState(null);

  const handleInfo = (meal, mealType) => {
    setDetailMeal(meal);
    setDetailMealType(mealType);
  };

  const handleMakeTodayFromDetail = async () => {
    if (detailMeal && detailMealType) {
      const userEmail = localStorage.getItem("userEmail");
      if (userEmail) {
        try {
          await axios.post(`${API}/actions`, {
            user_email: userEmail, action_type: "select",
            meal_id: detailMeal.meal_id || detailMeal.id, meal_name: detailMeal.meal_name,
            meal_type: detailMealType, cuisine: detailMeal.cuisine || "", base: detailMeal.base || "", complexity: detailMeal.complexity || ""
          });
        } catch (e) { /* silent */ }
      }
      handleMealSelected(detailMealType, detailMeal);
    }
  };

  // Change = open Meal Selection Page for a selected meal type
  const handleChange = (mealType) => {
    setSelectedMealType(mealType);
  };

  // Show welcome page if not logged in
  if (!isLoggedIn) {
    return <WelcomePage onEnter={handleEnter} />;
  }

  // Show welcome onboarding for first-time users
  if (showWelcomeOnboarding) {
    return <WelcomeOnboarding onStart={handleWelcomeComplete} />;
  }

  // Show profile setup
  if (showProfileSetup) {
    return <ProfileSetup memberId={memberId} onComplete={handleProfileComplete} />;
  }

  // Show personalizing transition
  if (showPersonalizing) {
    return <PersonalizingScreen onDone={handlePersonalizingDone} />;
  }

  // Show meal detail from home (i) icon — works for any planning tab
  if (activeTab !== 'history' && detailMeal) {
    return (
      <div className="app-container">
        <MealDetailPage
          meal={detailMeal}
          onBack={() => { setDetailMeal(null); setDetailMealType(null); }}
          onMakeToday={handleMakeTodayFromDetail}
        />
      </div>
    );
  }

  // Meal Selection Page (opened via X or Change) — works for any planning tab
  if (activeTab !== 'history' && selectedMealType) {
    return (
      <div className="app-container">
        <SwipeInterface 
          mealType={selectedMealType}
          onBack={() => setSelectedMealType(null)}
          onMealSelected={handleMealSelected}
        />
      </div>
    );
  }

  return (
    <div className="app-container">
      <HomeContent
        userName={userName}
        todaysMeals={activeMeals}
        topPicks={activeTopPicks}
        loadingStates={activeLoading}
        onTick={handleTick}
        onSkip={handleSkip}
        onInfo={handleInfo}
        onChange={handleChange}
        activeTab={activeTab}
        onTabChange={setActiveTab}
      />
    </div>
  );
};

// History Page - Shows past meal selections by date
const HistoryPage = () => {
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const userEmail = localStorage.getItem("userEmail");

  useEffect(() => {
    const fetchHistory = async () => {
      if (!userEmail) {
        setLoading(false);
        return;
      }
      
      try {
        setLoading(true);
        const response = await axios.get(`${API}/history/${userEmail}`);
        setHistory(response.data);
      } catch (e) {
        console.error("Error fetching history:", e);
        toast.error("Couldn't load history");
      } finally {
        setLoading(false);
      }
    };

    fetchHistory();
  }, [userEmail]);

  const formatDate = (dateStr) => {
    const date = new Date(dateStr);
    const today = new Date();
    const yesterday = new Date(today);
    yesterday.setDate(yesterday.getDate() - 1);

    if (dateStr === today.toISOString().split('T')[0]) {
      return "Today";
    } else if (dateStr === yesterday.toISOString().split('T')[0]) {
      return "Yesterday";
    } else {
      return date.toLocaleDateString('en-IN', { 
        weekday: 'long',
        day: 'numeric', 
        month: 'short',
        year: date.getFullYear() !== today.getFullYear() ? 'numeric' : undefined
      });
    }
  };

  const getMealIcon = (mealType) => {
    switch(mealType?.toLowerCase()) {
      case 'breakfast': return <Sunrise size={16} className="text-amber-600" />;
      case 'lunch': return <Sun size={16} className="text-orange-600" />;
      case 'dinner': return <Moon size={16} className="text-indigo-600" />;
      default: return <Utensils size={16} className="text-muted-foreground" />;
    }
  };

  if (loading) {
    return (
      <div className="app-container py-16 flex flex-col items-center justify-center min-h-[60vh]" data-testid="history-loading">
        <div className="w-16 h-16 rounded-full bg-primary/10 flex items-center justify-center mb-6 animate-pulse">
          <History size={32} className="text-primary" strokeWidth={1.5} />
        </div>
        <p className="text-muted-foreground animate-fade-in">Loading your meal history...</p>
      </div>
    );
  }

  if (!userEmail) {
    return (
      <div className="app-container py-16 flex flex-col items-center justify-center min-h-[60vh]" data-testid="history-no-user">
        <div className="w-16 h-16 rounded-full bg-muted flex items-center justify-center mb-6">
          <History size={32} className="text-muted-foreground" strokeWidth={1.5} />
        </div>
        <h2 className="heading-section text-xl mb-2">Please login first</h2>
        <p className="text-muted-foreground">Your meal history will appear here</p>
      </div>
    );
  }

  return (
    <div className="app-container py-8 md:py-12" data-testid="history-page">
      {/* Header */}
      <section className="mb-8 md:mb-12 animate-fade-in-up">
        <div className="flex items-center gap-3 mb-4">
          <div className="w-12 h-12 rounded-full bg-primary/10 flex items-center justify-center">
            <History size={24} className="text-primary" strokeWidth={1.5} />
          </div>
          <div>
            <h1 className="heading-display text-3xl md:text-4xl">Meal History</h1>
            <p className="text-muted-foreground text-sm">Your past meal selections</p>
          </div>
        </div>
      </section>

      {/* History List */}
      {history.length === 0 ? (
        <div className="text-center py-16 animate-fade-in-up" data-testid="history-empty">
          <div className="w-20 h-20 rounded-full bg-muted flex items-center justify-center mx-auto mb-6">
            <Calendar size={36} className="text-muted-foreground" strokeWidth={1.5} />
          </div>
          <h2 className="heading-section text-xl mb-2">No meals yet</h2>
          <p className="text-muted-foreground max-w-sm mx-auto">
            Start selecting meals for your day and they'll appear here as your history.
          </p>
        </div>
      ) : (
        <div className="space-y-6 animate-fade-in-up">
          {history.map((day, index) => (
            <div 
              key={day.date} 
              className="bg-white rounded-3xl border border-border/40 overflow-hidden"
              style={{ animationDelay: `${index * 100}ms` }}
            >
              {/* Date Header */}
              <div className="bg-muted/30 px-6 py-4 border-b border-border/40">
                <div className="flex items-center gap-2">
                  <Calendar size={18} className="text-primary" />
                  <h3 className="font-semibold text-foreground">{formatDate(day.date)}</h3>
                  <span className="text-xs text-muted-foreground ml-auto">{day.date}</span>
                </div>
              </div>
              
              {/* Meals for this date */}
              <div className="divide-y divide-border/40">
                {day.meals
                  .sort((a, b) => {
                    const order = { breakfast: 1, lunch: 2, dinner: 3 };
                    return (order[a.meal_type] || 4) - (order[b.meal_type] || 4);
                  })
                  .map((meal) => (
                    <div key={meal.id} className="flex items-center gap-4 p-4 hover:bg-muted/20 transition-colors">
                      {/* Meal Image */}
                      <div className="w-16 h-16 rounded-2xl overflow-hidden bg-muted shrink-0">
                        <img 
                          src={meal.meal_image || "https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=200"}
                          alt={meal.meal_name}
                          className="w-full h-full object-cover"
                        />
                      </div>
                      
                      {/* Meal Info */}
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2 mb-1">
                          {getMealIcon(meal.meal_type)}
                          <span className="text-xs text-muted-foreground capitalize">{meal.meal_type}</span>
                        </div>
                        <p className="font-medium text-foreground truncate">{meal.meal_name}</p>
                      </div>
                    </div>
                  ))}
              </div>
            </div>
          ))}
        </div>
      )}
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
        // Fetch all meals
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
    : meals.filter(m => m.primary_meal_type?.toLowerCase() === activeFilter);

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

// Profile Page - View and edit preferences
const ProfilePage = () => {
  const navigate = useNavigate();
  const [member, setMember] = useState(null);
  const [loading, setLoading] = useState(true);
  const [editing, setEditing] = useState(false);
  const [showPersonalizing, setShowPersonalizing] = useState(false);
  const [userEmail] = useState(() => localStorage.getItem("userEmail"));
  const [userName] = useState(() => localStorage.getItem("userName"));
  const [memberId] = useState(() => localStorage.getItem("memberId"));

  const dietLabels = { VEGETARIAN: "Vegetarian", EGGETARIAN: "Egg lover", NON_VEG: "Non-Veg" };
  const foodRelLabels = { keeping_it_light: "Keeping it light", balanced: "Balanced", watching_sugar: "Watching sugar", food_is_joy: "Food makes me happy" };
  const cuisineLabels = { north_indian: "North Indian", south_indian: "South Indian", continental: "Continental", chinese_indo: "Indo-Chinese", chaat: "Chaat", gujarati: "Gujarati", italian: "Italian", mexican: "Mexican" };

  const fetchMember = useCallback(async (signal) => {
    if (!userEmail) { setLoading(false); return; }
    try {
      const res = await axios.get(`${API}/member/by-email/${encodeURIComponent(userEmail)}`, { signal });
      setMember(res.data.member);
    } catch (err) {
      if (err.name !== 'CanceledError') console.error("Error fetching member:", err);
    } finally {
      setLoading(false);
    }
  }, [userEmail]);

  useEffect(() => {
    const controller = new AbortController();
    fetchMember(controller.signal);
    return () => controller.abort();
  }, [fetchMember]);

  const handleEditComplete = () => {
    setEditing(false);
    setShowPersonalizing(true);
  };

  const handlePersonalizingDone = useCallback(() => {
    setShowPersonalizing(false);
    navigate("/", { state: { refreshPicks: true } });
  }, [navigate]);

  if (!userEmail) {
    return (
      <div className="app-container py-16 text-center">
        <p className="text-muted-foreground">Please log in to view your profile.</p>
      </div>
    );
  }

  if (editing) {
    return (
      <ProfileSetup
        memberId={memberId}
        onComplete={handleEditComplete}
        initialData={member ? { dietary_type: member.dietary_type, food_relationship: member.food_relationship, preferred_cuisines: member.preferred_cuisines } : null}
      />
    );
  }

  if (showPersonalizing) {
    return <PersonalizingScreen onDone={handlePersonalizingDone} />;
  }

  if (loading) {
    return (
      <div className="app-container py-16 flex justify-center">
        <RefreshCw size={24} className="animate-spin text-primary" />
      </div>
    );
  }

  return (
    <div className="app-container py-8 sm:py-12 max-w-lg mx-auto px-6" data-testid="profile-page">
      {/* Header */}
      <div className="text-center mb-10">
        <div className="w-16 h-16 rounded-full bg-primary/10 flex items-center justify-center mx-auto mb-4">
          <UserCircle size={32} className="text-primary" strokeWidth={1.5} />
        </div>
        <h1 className="text-2xl sm:text-3xl font-bold text-foreground" style={{ fontFamily: 'serif' }}>
          {userName || "Your Profile"}
        </h1>
        <p className="text-sm text-muted-foreground mt-1">{userEmail}</p>
      </div>

      {/* Preferences Card */}
      {member?.preferences_completed ? (
        <div className="space-y-4">
          {/* Diet */}
          <div className="bg-white rounded-2xl border border-border/40 p-5" data-testid="profile-diet-card">
            <p className="text-xs text-muted-foreground uppercase tracking-wide mb-1">I prefer</p>
            <p className="text-lg font-semibold text-foreground">{dietLabels[member.dietary_type] || member.dietary_type}</p>
          </div>

          {/* Food Relationship */}
          <div className="bg-white rounded-2xl border border-border/40 p-5" data-testid="profile-food-rel-card">
            <p className="text-xs text-muted-foreground uppercase tracking-wide mb-1">My relationship with food</p>
            <p className="text-lg font-semibold text-foreground">{foodRelLabels[member.food_relationship] || member.food_relationship}</p>
          </div>

          {/* Cuisines */}
          <div className="bg-white rounded-2xl border border-border/40 p-5" data-testid="profile-cuisines-card">
            <p className="text-xs text-muted-foreground uppercase tracking-wide mb-2">Cuisines I love</p>
            {member.preferred_cuisines?.length > 0 ? (
              <div className="flex flex-wrap gap-2">
                {member.preferred_cuisines.map((c) => (
                  <span key={c} className="px-3 py-1 rounded-full bg-primary/10 text-primary text-sm font-medium">
                    {cuisineLabels[c] || c}
                  </span>
                ))}
              </div>
            ) : (
              <p className="text-muted-foreground text-sm">No cuisines selected</p>
            )}
          </div>

          {/* Edit Button */}
          <Button
            onClick={() => setEditing(true)}
            className="w-full rounded-2xl py-5 text-base gap-2 mt-6"
            variant="outline"
            data-testid="profile-edit-btn"
          >
            <Pencil size={16} />
            Edit Preferences
          </Button>
        </div>
      ) : (
        <div className="text-center py-8">
          <p className="text-muted-foreground mb-4">You haven't set up your preferences yet.</p>
          <Button
            onClick={() => setEditing(true)}
            className="rounded-2xl px-8 py-5 text-base gap-2"
            data-testid="profile-setup-btn"
          >
            <Sparkles size={16} />
            Set Up Preferences
          </Button>
        </div>
      )}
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

// Admin Panel (Hidden route - accessible via /admin)
const AdminPage = () => {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [adminToken, setAdminToken] = useState(() => localStorage.getItem("adminToken") || "");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [checkingToken, setCheckingToken] = useState(true);
  
  // Form state for new dish
  const [dishForm, setDishForm] = useState({
    meal_name: "",
    components: "",
    primary_meal_type: "Lunch",
    secondary_meal_type: "",
    cuisine: "Indian",
    base: "Rice",
    complexity: "Easy",
    prep_time_min: 30,
    jain_safe: true,
    notes: "",
    calories: 350,
    protein: 10,
    diabetic_score: 3,
    ingredients: "",
    steps: ""
  });
  const [imageFile, setImageFile] = useState(null);
  const [imagePreview, setImagePreview] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  
  // Tab & Analytics state
  const [activeTab, setActiveTab] = useState("analytics");
  const [analytics, setAnalytics] = useState(null);
  const [analyticsLoading, setAnalyticsLoading] = useState(false);
  const [expandedUser, setExpandedUser] = useState(null);
  const [cleaningUp, setCleaningUp] = useState(false);

  const fetchAnalytics = async (token) => {
    setAnalyticsLoading(true);
    try {
      const response = await axios.get(`${BACKEND_URL}/api/admin/analytics?token=${token}`);
      if (response.data.success) {
        setAnalytics(response.data);
      }
    } catch (error) {
      console.error("Error fetching analytics:", error);
    }
    setAnalyticsLoading(false);
  };

  const handleCleanupTestUsers = async () => {
    if (!window.confirm("Remove all test/dummy users (example.com emails, 0 activity)? Real users are safe.")) return;
    setCleaningUp(true);
    try {
      const response = await axios.delete(`${BACKEND_URL}/api/admin/test-users?token=${adminToken}`);
      if (response.data.success) {
        toast.success(response.data.message);
        fetchAnalytics(adminToken);
      }
    } catch (error) {
      toast.error("Failed to clean up test users");
    }
    setCleaningUp(false);
  };

  // Check existing token on mount
  useEffect(() => {
    const verifyToken = async () => {
      if (!adminToken) {
        setCheckingToken(false);
        return;
      }
      
      try {
        const response = await axios.get(`${BACKEND_URL}/api/admin/verify?token=${adminToken}`);
        if (response.data.success) {
          setIsAuthenticated(true);
          fetchAnalytics(adminToken);
        }
      } catch (error) {
        localStorage.removeItem("adminToken");
        setAdminToken("");
      }
      setCheckingToken(false);
    };
    
    verifyToken();
  }, [adminToken]);

  const handleLogin = async (e) => {
    e.preventDefault();
    setLoading(true);
    
    try {
      const response = await axios.post(`${BACKEND_URL}/api/admin/login`, {
        email,
        password
      });
      
      if (response.data.success) {
        setAdminToken(response.data.token);
        localStorage.setItem("adminToken", response.data.token);
        setIsAuthenticated(true);
        fetchAnalytics(response.data.token);
        toast.success("Welcome, Admin!");
      }
    } catch (error) {
      toast.error(error.response?.data?.detail || "Invalid credentials");
    }
    
    setLoading(false);
  };

  const handleLogout = () => {
    localStorage.removeItem("adminToken");
    setAdminToken("");
    setIsAuthenticated(false);
    toast.success("Logged out");
  };

  const handleImageChange = (e) => {
    const file = e.target.files[0];
    if (file) {
      setImageFile(file);
      const reader = new FileReader();
      reader.onloadend = () => {
        setImagePreview(reader.result);
      };
      reader.readAsDataURL(file);
    }
  };

  const handleSubmitDish = async (e) => {
    e.preventDefault();
    
    if (!imageFile) {
      toast.error("Please select an image");
      return;
    }
    
    setSubmitting(true);
    
    try {
      const formData = new FormData();
      formData.append("meal_name", dishForm.meal_name);
      formData.append("components", dishForm.components);
      formData.append("primary_meal_type", dishForm.primary_meal_type);
      formData.append("secondary_meal_type", dishForm.secondary_meal_type || "");
      formData.append("cuisine", dishForm.cuisine);
      formData.append("base", dishForm.base);
      formData.append("complexity", dishForm.complexity);
      formData.append("prep_time_min", dishForm.prep_time_min);
      formData.append("jain_safe", dishForm.jain_safe);
      formData.append("notes", dishForm.notes);
      formData.append("calories", dishForm.calories);
      formData.append("protein", dishForm.protein);
      formData.append("diabetic_score", dishForm.diabetic_score);
      formData.append("ingredients", dishForm.ingredients);
      formData.append("steps", dishForm.steps);
      formData.append("token", adminToken);
      formData.append("image", imageFile);
      
      const response = await axios.post(`${BACKEND_URL}/api/admin/dishes`, formData, {
        headers: { "Content-Type": "multipart/form-data" }
      });
      
      if (response.data.success) {
        toast.success(`Dish "${dishForm.meal_name}" added successfully!`);
        // Reset form
        setDishForm({
          meal_name: "",
          components: "",
          primary_meal_type: "Lunch",
          secondary_meal_type: "",
          cuisine: "Indian",
          base: "Rice",
          complexity: "Easy",
          prep_time_min: 30,
          jain_safe: true,
          notes: "",
          calories: 350,
          protein: 10,
          diabetic_score: 3,
          ingredients: "",
          steps: ""
        });
        setImageFile(null);
        setImagePreview(null);
      }
    } catch (error) {
      toast.error(error.response?.data?.detail || "Failed to add dish");
    }
    
    setSubmitting(false);
  };

  if (checkingToken) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin w-8 h-8 border-2 border-primary border-t-transparent rounded-full"></div>
      </div>
    );
  }

  // Login form
  if (!isAuthenticated) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center px-4">
        <div className="w-full max-w-md">
          <div className="bg-white rounded-2xl shadow-xl p-8 border border-border/40">
            <div className="text-center mb-8">
              <div className="w-16 h-16 rounded-full bg-primary/10 flex items-center justify-center mx-auto mb-4">
                <Shield size={32} className="text-primary" />
              </div>
              <h1 className="text-2xl font-bold text-foreground" data-testid="admin-login-title">Admin Panel</h1>
              <p className="text-muted-foreground mt-2">Sign in to manage dishes</p>
            </div>
            
            <form onSubmit={handleLogin} className="space-y-4" data-testid="admin-login-form">
              <div>
                <label className="block text-sm font-medium mb-2">Email</label>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full px-4 py-3 rounded-xl border border-border bg-background focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
                  placeholder="admin@example.com"
                  required
                  data-testid="admin-email-input"
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-2">Password</label>
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full px-4 py-3 rounded-xl border border-border bg-background focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
                  placeholder="••••••••"
                  required
                  data-testid="admin-password-input"
                />
              </div>
              <Button
                type="submit"
                disabled={loading}
                className="w-full btn-primary py-6 text-lg rounded-xl"
                data-testid="admin-login-submit"
              >
                {loading ? "Signing in..." : "Sign In"}
              </Button>
            </form>
          </div>
        </div>
      </div>
    );
  }

  // Helper to format "last active" as relative time
  const formatLastActive = (isoStr) => {
    if (!isoStr || isoStr === "Never") return "Never";
    try {
      const d = new Date(isoStr);
      const now = new Date();
      const diffMs = now - d;
      const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));
      if (diffDays === 0) return "Today";
      if (diffDays === 1) return "Yesterday";
      if (diffDays < 7) return `${diffDays} days ago`;
      if (diffDays < 30) return `${Math.floor(diffDays / 7)} weeks ago`;
      return `${Math.floor(diffDays / 30)} months ago`;
    } catch { return isoStr; }
  };

  const statusConfig = {
    active: { label: "Active", color: "bg-green-100 text-green-700", dot: "bg-green-500" },
    dormant: { label: "Dormant", color: "bg-yellow-100 text-yellow-700", dot: "bg-yellow-500" },
    inactive: { label: "Inactive", color: "bg-red-100 text-red-700", dot: "bg-red-500" }
  };

  // Admin dashboard
  return (
    <div className="min-h-screen bg-background py-8 px-4">
      <div className="max-w-4xl mx-auto">
        {/* Header */}
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold text-foreground">Admin Panel</h1>
            <p className="text-muted-foreground text-sm">Manage dishes & track users</p>
          </div>
          <Button variant="outline" onClick={handleLogout} className="gap-2" data-testid="admin-logout-btn">
            <LogOut size={18} />
            Logout
          </Button>
        </div>

        {/* Tabs */}
        <div className="flex gap-2 mb-6" data-testid="admin-tabs">
          <button
            onClick={() => { setActiveTab("analytics"); if (!analytics) fetchAnalytics(adminToken); }}
            className={`flex items-center gap-2 px-4 py-2.5 rounded-xl text-sm font-medium transition-all ${
              activeTab === "analytics" 
                ? "bg-primary text-white shadow-md" 
                : "bg-white text-muted-foreground border border-border hover:bg-muted/50"
            }`}
            data-testid="admin-tab-analytics"
          >
            <BarChart3 size={16} />
            Analytics
          </button>
          <button
            onClick={() => setActiveTab("add-dish")}
            className={`flex items-center gap-2 px-4 py-2.5 rounded-xl text-sm font-medium transition-all ${
              activeTab === "add-dish" 
                ? "bg-primary text-white shadow-md" 
                : "bg-white text-muted-foreground border border-border hover:bg-muted/50"
            }`}
            data-testid="admin-tab-add-dish"
          >
            <Plus size={16} />
            Add Dish
          </button>
        </div>

        {/* Analytics Tab */}
        {activeTab === "analytics" && (
          <div data-testid="admin-analytics-section">
            {analyticsLoading ? (
              <div className="flex items-center justify-center py-20">
                <div className="animate-spin w-8 h-8 border-2 border-primary border-t-transparent rounded-full"></div>
              </div>
            ) : analytics ? (
              <>
                {/* Summary Cards */}
                <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 mb-6" data-testid="analytics-summary-cards">
                  <div className="bg-white rounded-xl p-4 border border-border/40 shadow-sm">
                    <p className="text-xs text-muted-foreground mb-1">Total Users</p>
                    <p className="text-2xl font-bold text-foreground" data-testid="analytics-total-users">{analytics.summary.total_users}</p>
                  </div>
                  <div className="bg-white rounded-xl p-4 border border-border/40 shadow-sm">
                    <p className="text-xs text-muted-foreground mb-1">Active</p>
                    <p className="text-2xl font-bold text-green-600" data-testid="analytics-active-count">{analytics.summary.active}</p>
                    <p className="text-[10px] text-muted-foreground">last 7 days</p>
                  </div>
                  <div className="bg-white rounded-xl p-4 border border-border/40 shadow-sm">
                    <p className="text-xs text-muted-foreground mb-1">Dormant</p>
                    <p className="text-2xl font-bold text-yellow-600" data-testid="analytics-dormant-count">{analytics.summary.dormant}</p>
                    <p className="text-[10px] text-muted-foreground">8-30 days</p>
                  </div>
                  <div className="bg-white rounded-xl p-4 border border-border/40 shadow-sm">
                    <p className="text-xs text-muted-foreground mb-1">Inactive</p>
                    <p className="text-2xl font-bold text-red-500" data-testid="analytics-inactive-count">{analytics.summary.inactive}</p>
                    <p className="text-[10px] text-muted-foreground">30+ days</p>
                  </div>
                  <div className="bg-white rounded-xl p-4 border border-border/40 shadow-sm">
                    <p className="text-xs text-muted-foreground mb-1">Avg Meals/User</p>
                    <p className="text-2xl font-bold text-foreground" data-testid="analytics-avg-meals">{analytics.summary.avg_meals_per_user}</p>
                  </div>
                  <div className="bg-white rounded-xl p-4 border border-border/40 shadow-sm">
                    <p className="text-xs text-muted-foreground mb-1">Top Meal</p>
                    <p className="text-sm font-semibold text-foreground leading-tight" data-testid="analytics-top-meal">{analytics.summary.most_popular_meal}</p>
                  </div>
                </div>

                {/* User Table */}
                <div className="bg-white rounded-2xl shadow-lg border border-border/40 overflow-hidden" data-testid="analytics-user-table">
                  <div className="px-5 py-4 border-b border-border/40 flex items-center gap-2">
                    <Users size={18} className="text-primary" />
                    <h2 className="font-semibold text-foreground">User Activity ({analytics.users.length})</h2>
                    <div className="ml-auto flex items-center gap-3">
                      <button 
                        onClick={handleCleanupTestUsers}
                        disabled={cleaningUp}
                        className="text-xs text-red-500 hover:text-red-700 flex items-center gap-1"
                        data-testid="analytics-cleanup-btn"
                      >
                        <X size={12} /> {cleaningUp ? "Cleaning..." : "Remove test users"}
                      </button>
                      <button 
                        onClick={() => fetchAnalytics(adminToken)} 
                        className="text-xs text-muted-foreground hover:text-foreground flex items-center gap-1"
                        data-testid="analytics-refresh-btn"
                      >
                        <RefreshCw size={12} /> Refresh
                      </button>
                    </div>
                  </div>
                  
                  {/* Table Header - Desktop */}
                  <div className="hidden sm:grid grid-cols-[1fr_1.5fr_80px_80px_90px_80px] gap-2 px-5 py-2.5 bg-muted/30 text-xs font-medium text-muted-foreground border-b border-border/20">
                    <span>Name</span>
                    <span>Email</span>
                    <span>Meals</span>
                    <span>Actions</span>
                    <span>Last Active</span>
                    <span>Status</span>
                  </div>

                  {/* User Rows */}
                  <div className="divide-y divide-border/20">
                    {analytics.users.map((user, idx) => {
                      const sc = statusConfig[user.status] || statusConfig.inactive;
                      const isExpanded = expandedUser === idx;
                      
                      return (
                        <div key={user.email} data-testid={`analytics-user-row-${idx}`}>
                          {/* Main Row */}
                          <div 
                            className="grid grid-cols-[1fr_auto] sm:grid-cols-[1fr_1.5fr_80px_80px_90px_80px] gap-2 px-5 py-3 items-center hover:bg-muted/20 cursor-pointer transition-colors"
                            onClick={() => setExpandedUser(isExpanded ? null : idx)}
                          >
                            {/* Mobile: Name + Email stacked */}
                            <div className="sm:contents">
                              <div>
                                <p className="font-medium text-sm text-foreground truncate">{user.name}</p>
                                <p className="text-xs text-muted-foreground sm:hidden truncate">{user.email}</p>
                              </div>
                              <p className="hidden sm:block text-sm text-muted-foreground truncate">{user.email}</p>
                            </div>
                            
                            <div className="flex items-center gap-3 sm:contents">
                              <span className="hidden sm:block text-sm font-medium">{user.meals_selected}</span>
                              <span className="hidden sm:block text-sm text-muted-foreground">{user.total_actions}</span>
                              <span className="hidden sm:block text-xs text-muted-foreground">{formatLastActive(user.last_active)}</span>
                              <div className="flex items-center gap-1.5">
                                <span className={`w-2 h-2 rounded-full ${sc.dot}`}></span>
                                <span className={`text-xs px-2 py-0.5 rounded-full ${sc.color}`}>{sc.label}</span>
                                {isExpanded ? <ChevronUp size={14} className="text-muted-foreground" /> : <ChevronDown size={14} className="text-muted-foreground" />}
                              </div>
                            </div>
                          </div>
                          
                          {/* Expanded Details */}
                          {isExpanded && (
                            <div className="px-5 py-3 bg-muted/10 border-t border-border/10" data-testid={`analytics-user-detail-${idx}`}>
                              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs mb-3">
                                <div>
                                  <span className="text-muted-foreground">Joined:</span>
                                  <span className="ml-1 font-medium">{user.created_at}</span>
                                </div>
                                <div>
                                  <span className="text-muted-foreground">Likes:</span>
                                  <span className="ml-1 font-medium text-green-600">{user.likes}</span>
                                </div>
                                <div>
                                  <span className="text-muted-foreground">Skips:</span>
                                  <span className="ml-1 font-medium text-red-500">{user.skips}</span>
                                </div>
                                <div>
                                  <span className="text-muted-foreground">Selected:</span>
                                  <span className="ml-1 font-medium text-primary">{user.meals_selected}</span>
                                </div>
                              </div>
                              {user.meal_names && user.meal_names.length > 0 && (
                                <div>
                                  <p className="text-xs text-muted-foreground mb-1.5">Meals selected:</p>
                                  <div className="flex flex-wrap gap-1.5">
                                    {user.meal_names.map((name, i) => (
                                      <span key={i} className="text-xs bg-white border border-border/40 px-2 py-0.5 rounded-full">{name}</span>
                                    ))}
                                  </div>
                                </div>
                              )}
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </div>
                  
                  {analytics.users.length === 0 && (
                    <div className="py-12 text-center text-muted-foreground text-sm">No users yet</div>
                  )}
                </div>
              </>
            ) : (
              <div className="py-12 text-center text-muted-foreground">Failed to load analytics</div>
            )}
          </div>
        )}

        {/* Add Dish Tab */}
        {activeTab === "add-dish" && (
        <div className="bg-white rounded-2xl shadow-lg p-6 sm:p-8 border border-border/40">
          <h2 className="text-xl font-semibold mb-6 flex items-center gap-2">
            <Plus size={24} className="text-primary" />
            Add New Dish
          </h2>
          
          <form onSubmit={handleSubmitDish} className="space-y-5" data-testid="admin-add-dish-form">
            {/* Image Upload */}
            <div>
              <label className="block text-sm font-medium mb-2">Dish Image *</label>
              <div className="border-2 border-dashed border-border rounded-xl p-4 text-center" data-testid="admin-image-upload-area">
                {imagePreview ? (
                  <div className="relative">
                    <img src={imagePreview} alt="Preview" className="w-full h-48 object-cover rounded-lg" data-testid="admin-image-preview" />
                    <button
                      type="button"
                      onClick={() => { setImageFile(null); setImagePreview(null); }}
                      className="absolute top-2 right-2 bg-white rounded-full p-1 shadow"
                      data-testid="admin-image-remove-btn"
                    >
                      <X size={16} />
                    </button>
                  </div>
                ) : (
                  <label className="cursor-pointer block py-8">
                    <Upload size={40} className="mx-auto text-muted-foreground mb-2" />
                    <p className="text-muted-foreground">Click to upload image</p>
                    <input
                      type="file"
                      accept="image/*"
                      onChange={handleImageChange}
                      className="hidden"
                      data-testid="admin-image-file-input"
                    />
                  </label>
                )}
              </div>
            </div>

            {/* Meal Name */}
            <div>
              <label className="block text-sm font-medium mb-2">Meal Name *</label>
              <input
                type="text"
                value={dishForm.meal_name}
                onChange={(e) => setDishForm({...dishForm, meal_name: e.target.value})}
                className="w-full px-4 py-3 rounded-xl border border-border bg-background focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
                placeholder="e.g., Paneer Biryani"
                required
                data-testid="admin-meal-name-input"
              />
            </div>

            {/* Components */}
            <div>
              <label className="block text-sm font-medium mb-2">Components *</label>
              <input
                type="text"
                value={dishForm.components}
                onChange={(e) => setDishForm({...dishForm, components: e.target.value})}
                className="w-full px-4 py-3 rounded-xl border border-border bg-background focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
                placeholder="e.g., Rice + Paneer + Raita"
                required
                data-testid="admin-components-input"
              />
            </div>

            {/* Meal Type Row */}
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium mb-2">Primary Meal Type *</label>
                <select
                  value={dishForm.primary_meal_type}
                  onChange={(e) => setDishForm({...dishForm, primary_meal_type: e.target.value})}
                  className="w-full px-4 py-3 rounded-xl border border-border bg-background focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
                  data-testid="admin-primary-meal-type-select"
                >
                  <option value="Breakfast">Breakfast</option>
                  <option value="Lunch">Lunch</option>
                  <option value="Dinner">Dinner</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium mb-2">Secondary Type</label>
                <select
                  value={dishForm.secondary_meal_type}
                  onChange={(e) => setDishForm({...dishForm, secondary_meal_type: e.target.value})}
                  className="w-full px-4 py-3 rounded-xl border border-border bg-background focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
                  data-testid="admin-secondary-meal-type-select"
                >
                  <option value="">None</option>
                  <option value="Breakfast">Breakfast</option>
                  <option value="Lunch">Lunch</option>
                  <option value="Dinner">Dinner</option>
                </select>
              </div>
            </div>

            {/* Base & Cuisine Row */}
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium mb-2">Base</label>
                <select
                  value={dishForm.base}
                  onChange={(e) => setDishForm({...dishForm, base: e.target.value})}
                  className="w-full px-4 py-3 rounded-xl border border-border bg-background focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
                  data-testid="admin-base-select"
                >
                  <option value="Rice">Rice</option>
                  <option value="Roti">Roti</option>
                  <option value="Other">Other</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium mb-2">Cuisine</label>
                <select
                  value={dishForm.cuisine}
                  onChange={(e) => setDishForm({...dishForm, cuisine: e.target.value})}
                  className="w-full px-4 py-3 rounded-xl border border-border bg-background focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
                  data-testid="admin-cuisine-select"
                >
                  <option value="Indian">Indian</option>
                  <option value="North Indian">North Indian</option>
                  <option value="South Indian">South Indian</option>
                  <option value="Indo-Chinese">Indo-Chinese</option>
                  <option value="Continental">Continental</option>
                </select>
              </div>
            </div>

            {/* Complexity & Prep Time Row */}
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium mb-2">Complexity</label>
                <select
                  value={dishForm.complexity}
                  onChange={(e) => setDishForm({...dishForm, complexity: e.target.value})}
                  className="w-full px-4 py-3 rounded-xl border border-border bg-background focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
                  data-testid="admin-complexity-select"
                >
                  <option value="Easy">Easy</option>
                  <option value="Medium">Medium</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium mb-2">Prep Time (mins)</label>
                <input
                  type="number"
                  value={dishForm.prep_time_min}
                  onChange={(e) => setDishForm({...dishForm, prep_time_min: parseInt(e.target.value) || 30})}
                  className="w-full px-4 py-3 rounded-xl border border-border bg-background focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
                  min="5"
                  max="120"
                  data-testid="admin-prep-time-input"
                />
              </div>
            </div>

            {/* Notes */}
            <div>
              <label className="block text-sm font-medium mb-2">Notes / Description</label>
              <textarea
                value={dishForm.notes}
                onChange={(e) => setDishForm({...dishForm, notes: e.target.value})}
                className="w-full px-4 py-3 rounded-xl border border-border bg-background focus:ring-2 focus:ring-primary focus:border-transparent outline-none resize-none"
                rows={3}
                placeholder="Any special notes about this dish..."
                data-testid="admin-notes-textarea"
              />
            </div>

            {/* Jain Safe Toggle */}
            <div className="flex items-center gap-3">
              <input
                type="checkbox"
                id="jain_safe"
                checked={dishForm.jain_safe}
                onChange={(e) => setDishForm({...dishForm, jain_safe: e.target.checked})}
                className="w-5 h-5 rounded border-border text-primary focus:ring-primary"
                data-testid="admin-jain-safe-checkbox"
              />
              <label htmlFor="jain_safe" className="text-sm font-medium">Jain Safe (No onion/garlic)</label>
            </div>

            {/* Nutrition Section */}
            <div className="border-t border-border/40 pt-5 mt-2">
              <h3 className="text-sm font-semibold text-muted-foreground mb-4 uppercase tracking-wide">Nutrition (per serving ~300g)</h3>
              <div className="grid grid-cols-3 gap-4">
                <div>
                  <label className="block text-sm font-medium mb-2">Calories (kcal)</label>
                  <input
                    type="number"
                    value={dishForm.calories}
                    onChange={(e) => setDishForm({...dishForm, calories: parseInt(e.target.value) || 0})}
                    className="w-full px-4 py-3 rounded-xl border border-border bg-background focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
                    min="50" max="800"
                    data-testid="admin-calories-input"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-2">Protein (g)</label>
                  <input
                    type="number"
                    value={dishForm.protein}
                    onChange={(e) => setDishForm({...dishForm, protein: parseInt(e.target.value) || 0})}
                    className="w-full px-4 py-3 rounded-xl border border-border bg-background focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
                    min="0" max="50"
                    data-testid="admin-protein-input"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-2">Diabetic Score (1-5)</label>
                  <select
                    value={dishForm.diabetic_score}
                    onChange={(e) => setDishForm({...dishForm, diabetic_score: parseInt(e.target.value)})}
                    className="w-full px-4 py-3 rounded-xl border border-border bg-background focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
                    data-testid="admin-diabetic-score-select"
                  >
                    <option value={1}>1 - Avoid</option>
                    <option value={2}>2 - Occasional</option>
                    <option value={3}>3 - Okay</option>
                    <option value={4}>4 - Good</option>
                    <option value={5}>5 - Best</option>
                  </select>
                </div>
              </div>
            </div>

            {/* Recipe Section */}
            <div className="border-t border-border/40 pt-5 mt-2">
              <h3 className="text-sm font-semibold text-muted-foreground mb-4 uppercase tracking-wide">Recipe</h3>
              <div className="space-y-4">
                <div>
                  <label className="block text-sm font-medium mb-2">Ingredients (one per line)</label>
                  <textarea
                    value={dishForm.ingredients}
                    onChange={(e) => setDishForm({...dishForm, ingredients: e.target.value})}
                    className="w-full px-4 py-3 rounded-xl border border-border bg-background focus:ring-2 focus:ring-primary focus:border-transparent outline-none resize-none"
                    rows={5}
                    placeholder={"2 cups rice\n1 onion, chopped\n1 tsp cumin seeds\nSalt to taste"}
                    data-testid="admin-ingredients-textarea"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium mb-2">Steps (one per line)</label>
                  <textarea
                    value={dishForm.steps}
                    onChange={(e) => setDishForm({...dishForm, steps: e.target.value})}
                    className="w-full px-4 py-3 rounded-xl border border-border bg-background focus:ring-2 focus:ring-primary focus:border-transparent outline-none resize-none"
                    rows={5}
                    placeholder={"Wash and soak rice for 20 minutes.\nHeat oil, add cumin seeds.\nAdd rice and water, cook until done."}
                    data-testid="admin-steps-textarea"
                  />
                </div>
              </div>
            </div>

            {/* Submit Button */}
            <Button
              type="submit"
              disabled={submitting}
              className="w-full btn-primary py-6 text-lg rounded-xl gap-2"
              data-testid="admin-submit-dish-btn"
            >
              {submitting ? (
                <>
                  <div className="animate-spin w-5 h-5 border-2 border-white border-t-transparent rounded-full"></div>
                  Adding Dish...
                </>
              ) : (
                <>
                  <Plus size={20} />
                  Add Dish to Menu
                </>
              )}
            </Button>
          </form>
        </div>
        )}
      </div>
    </div>
  );
};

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
    return () => {
      window.removeEventListener("storage", checkLogin);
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

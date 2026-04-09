import { useState, useEffect } from "react";
import axios from "axios";
import { toast } from "sonner";
import { BookOpen, Sunrise, Sun, Moon, Flame, Dumbbell, Timer, Sparkles } from "lucide-react";
import { Tabs, TabsList, TabsTrigger } from "../components/ui/tabs";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

// Simple meal card for library
const LibraryMealCard = ({ meal }) => {
  return (
    <div className="bg-white rounded-3xl border border-border/40 overflow-hidden hover:shadow-md transition-shadow" data-testid={`library-meal-${meal.meal_id}`}>
      <div className="aspect-[4/3] overflow-hidden relative">
        <img src={meal.image_url} alt={meal.meal_name}
          className="w-full h-full object-cover hover:scale-105 transition-transform duration-500"
          onError={(e) => { e.target.src = "https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=400"; }} />
        <div className="absolute top-3 left-3 flex gap-1.5">
          <span className="px-2.5 py-1 rounded-full bg-white/90 backdrop-blur-sm text-[10px] font-bold uppercase tracking-wide text-primary">
            {meal.primary_meal_type}
          </span>
          {meal.cuisine && (
            <span className="px-2.5 py-1 rounded-full bg-white/90 backdrop-blur-sm text-[10px] font-medium text-foreground/70">
              {meal.cuisine}
            </span>
          )}
        </div>
      </div>
      <div className="p-4">
        <h3 className="font-bold text-foreground mb-2" style={{ fontFamily: 'Playfair Display, serif' }}>
          {meal.meal_name}
        </h3>
        <p className="text-xs text-muted-foreground line-clamp-2 mb-3">{meal.components}</p>
        <div className="flex items-center gap-3 text-xs text-muted-foreground">
          {meal.calories > 0 && <span className="flex items-center gap-1"><Flame size={12} className="text-orange-500" />{meal.calories} kcal</span>}
          {meal.protein > 0 && <span className="flex items-center gap-1"><Dumbbell size={12} className="text-blue-500" />{meal.protein}g</span>}
          <span className="flex items-center gap-1"><Timer size={12} />{meal.prep_time_min}m</span>
        </div>
      </div>
    </div>
  );
};

const LibraryPage = () => {
  const [meals, setMeals] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeFilter, setActiveFilter] = useState("all");

  useEffect(() => {
    const fetchMeals = async () => {
      try {
        setLoading(true);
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
      <section className="mb-8 md:mb-12 animate-fade-in-up">
        <h1 className="heading-display text-3xl md:text-4xl mb-4">Meal Library</h1>
        <p className="text-body text-lg max-w-xl">Browse all available meals. Each one chosen for simplicity and comfort.</p>
      </section>

      <section className="mb-8 animate-fade-in-up animation-delay-100">
        <Tabs value={activeFilter} onValueChange={setActiveFilter}>
          <TabsList className="bg-muted/50 p-1 rounded-full">
            <TabsTrigger value="all" className="rounded-full px-4 data-[state=active]:bg-white data-[state=active]:shadow-sm" data-testid="filter-all">
              All ({meals.length})
            </TabsTrigger>
            <TabsTrigger value="breakfast" className="rounded-full px-4 data-[state=active]:bg-white data-[state=active]:shadow-sm" data-testid="filter-breakfast">
              <Sunrise size={14} className="mr-1" strokeWidth={1.5} />Breakfast
            </TabsTrigger>
            <TabsTrigger value="lunch" className="rounded-full px-4 data-[state=active]:bg-white data-[state=active]:shadow-sm" data-testid="filter-lunch">
              <Sun size={14} className="mr-1" strokeWidth={1.5} />Lunch
            </TabsTrigger>
            <TabsTrigger value="dinner" className="rounded-full px-4 data-[state=active]:bg-white data-[state=active]:shadow-sm" data-testid="filter-dinner">
              <Moon size={14} className="mr-1" strokeWidth={1.5} />Dinner
            </TabsTrigger>
          </TabsList>
        </Tabs>
      </section>

      <section className="animate-fade-in-up animation-delay-200">
        {filteredMeals.length === 0 ? (
          <div className="text-center py-16" data-testid="no-meals"><p className="text-muted-foreground">No meals found</p></div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 md:gap-8">
            {filteredMeals.map((meal, index) => (
              <div key={meal.id} className="animate-fade-in" style={{ animationDelay: `${index * 50}ms` }}>
                <LibraryMealCard meal={meal} />
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
};

export default LibraryPage;

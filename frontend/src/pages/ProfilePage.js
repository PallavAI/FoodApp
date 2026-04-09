import { useState, useEffect, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import axios from "axios";
import { toast } from "sonner";
import { UserCircle, Pencil, Sparkles, RefreshCw, Check, Leaf, Egg, Drumstick, Heart, Scale, Candy, AlertCircle, ArrowRight, ChefHat } from "lucide-react";
import { Button } from "../components/ui/button";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

// Profile Setup Screen - Friendly 3-question onboarding
const ProfileSetup = ({ memberId, onComplete, initialData }) => {
  const [step, setStep] = useState(1);
  const [dietType, setDietType] = useState(initialData?.dietary_type || "");
  const [foodRelationship, setFoodRelationship] = useState(initialData?.food_relationship || "");
  const [selectedCuisines, setSelectedCuisines] = useState(initialData?.preferred_cuisines || []);
  const [saving, setSaving] = useState(false);

  const dietOptions = [
    { value: "VEGETARIAN", label: "Vegetarian", desc: "Plant-based + dairy", icon: Leaf },
    { value: "EGGETARIAN", label: "Egg lover", desc: "Vegetarian + eggs", icon: Egg },
    { value: "NON_VEG", label: "Non-Veg", desc: "Everything goes", icon: Drumstick }
  ];

  const foodRelOptions = [
    { value: "keeping_it_light", label: "Keeping it light", desc: "Prefer lighter, healthier meals", icon: Leaf },
    { value: "balanced", label: "Balanced", desc: "A mix of healthy and indulgent", icon: Scale },
    { value: "watching_sugar", label: "Watching sugar", desc: "Diabetic-friendly options", icon: AlertCircle },
    { value: "food_is_joy", label: "Food makes me happy", desc: "Bring on the flavors!", icon: Heart }
  ];

  const cuisineOptions = [
    { value: "north_indian", label: "North Indian" },
    { value: "south_indian", label: "South Indian" },
    { value: "continental", label: "Continental" },
    { value: "chinese_indo", label: "Indo-Chinese" },
    { value: "chaat", label: "Chaat" },
    { value: "gujarati", label: "Gujarati" },
    { value: "italian", label: "Italian" },
    { value: "mexican", label: "Mexican" }
  ];

  const toggleCuisine = (val) => {
    setSelectedCuisines(prev => prev.includes(val) ? prev.filter(c => c !== val) : [...prev, val]);
  };

  const handleSave = async () => {
    if (!memberId) { console.error("No memberId"); onComplete(); return; }
    setSaving(true);
    try {
      await axios.post(`${API}/member/${memberId}/profile`, {
        dietary_type: dietType,
        food_relationship: foodRelationship,
        preferred_cuisines: selectedCuisines,
        preferences_completed: true
      });
      onComplete();
    } catch (err) {
      console.error("Error saving:", err);
      toast.error("Failed to save preferences");
    } finally {
      setSaving(false);
    }
  };

  const handleNext = () => {
    if (step === 1 && !dietType) { toast.error("Please pick one"); return; }
    if (step === 2 && !foodRelationship) { toast.error("Please pick one"); return; }
    if (step < 3) { setStep(step + 1); return; }
    handleSave();
  };

  return (
    <div className="min-h-screen flex flex-col items-center justify-center px-6 py-12" data-testid="profile-setup">
      <div className="w-full max-w-sm">
        <div className="text-center mb-8">
          <div className="w-14 h-14 rounded-full bg-primary/10 flex items-center justify-center mx-auto mb-4">
            <ChefHat size={28} className="text-primary" strokeWidth={1.5} />
          </div>
          <p className="text-xs text-muted-foreground uppercase tracking-widest mb-1">Step {step} of 3</p>
          <h2 className="text-xl font-bold text-foreground" style={{ fontFamily: 'Playfair Display, serif' }}>
            {step === 1 ? "What do you eat?" : step === 2 ? "Your food vibe" : "Cuisines I love"}
          </h2>
        </div>

        {step === 1 && (
          <div className="space-y-4" data-testid="profile-step-1">
            {dietOptions.map(opt => {
              const Icon = opt.icon;
              return (
                <button key={opt.value} onClick={() => setDietType(opt.value)}
                  className={`w-full flex items-center gap-4 p-5 rounded-2xl border-2 transition-all text-left ${
                    dietType === opt.value ? 'border-primary bg-primary/5 shadow-md shadow-primary/10' : 'border-border/40 bg-white hover:border-primary/30'}`}
                  data-testid={`diet-option-${opt.value}`}>
                  <div className={`w-10 h-10 rounded-full flex items-center justify-center ${dietType === opt.value ? 'bg-primary/20' : 'bg-muted'}`}>
                    <Icon size={20} className={dietType === opt.value ? 'text-primary' : 'text-muted-foreground'} />
                  </div>
                  <div>
                    <p className="font-semibold text-foreground">{opt.label}</p>
                    <p className="text-xs text-muted-foreground">{opt.desc}</p>
                  </div>
                  {dietType === opt.value && <Check size={20} className="text-primary ml-auto" />}
                </button>
              );
            })}
          </div>
        )}

        {step === 2 && (
          <div className="space-y-4" data-testid="profile-step-2">
            {foodRelOptions.map(opt => {
              const Icon = opt.icon;
              return (
                <button key={opt.value} onClick={() => setFoodRelationship(opt.value)}
                  className={`w-full flex items-center gap-4 p-5 rounded-2xl border-2 transition-all text-left ${
                    foodRelationship === opt.value ? 'border-primary bg-primary/5 shadow-md shadow-primary/10' : 'border-border/40 bg-white hover:border-primary/30'}`}
                  data-testid={`food-rel-option-${opt.value}`}>
                  <div className={`w-10 h-10 rounded-full flex items-center justify-center ${foodRelationship === opt.value ? 'bg-primary/20' : 'bg-muted'}`}>
                    <Icon size={20} className={foodRelationship === opt.value ? 'text-primary' : 'text-muted-foreground'} />
                  </div>
                  <div>
                    <p className="font-semibold text-foreground">{opt.label}</p>
                    <p className="text-xs text-muted-foreground">{opt.desc}</p>
                  </div>
                  {foodRelationship === opt.value && <Check size={20} className="text-primary ml-auto" />}
                </button>
              );
            })}
          </div>
        )}

        {step === 3 && (
          <div className="space-y-3" data-testid="profile-step-3">
            <p className="text-sm text-muted-foreground text-center mb-2">Pick as many as you like</p>
            <div className="grid grid-cols-2 gap-3">
              {cuisineOptions.map(opt => (
                <button key={opt.value} onClick={() => toggleCuisine(opt.value)}
                  className={`p-4 rounded-2xl border-2 transition-all text-center ${
                    selectedCuisines.includes(opt.value) ? 'border-primary bg-primary/5 shadow-md shadow-primary/10' : 'border-border/40 bg-white hover:border-primary/30'}`}
                  data-testid={`cuisine-option-${opt.value}`}>
                  <p className="font-semibold text-sm text-foreground">{opt.label}</p>
                  {selectedCuisines.includes(opt.value) && <Check size={16} className="text-primary mx-auto mt-1" />}
                </button>
              ))}
            </div>
          </div>
        )}

        <Button onClick={handleNext} disabled={saving}
          className="w-full rounded-2xl py-6 text-base mt-8 gap-2" data-testid="profile-next-btn">
          {saving ? <RefreshCw size={18} className="animate-spin" /> : step < 3 ? <><span>Next</span><ArrowRight size={18} /></> : <><span>Done</span><Check size={18} /></>}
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
    <div className="min-h-screen flex flex-col items-center justify-center px-6">
      <div className="w-16 h-16 rounded-full bg-primary/10 flex items-center justify-center mb-6 animate-pulse">
        <Sparkles size={28} className="text-primary" />
      </div>
      <h2 className="text-xl font-bold text-foreground mb-2" style={{ fontFamily: 'Playfair Display, serif' }}>Personalizing...</h2>
      <p className="text-sm text-muted-foreground">Tuning your recommendations</p>
    </div>
  );
};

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

  const handleEditComplete = () => { setEditing(false); setShowPersonalizing(true); };

  const handlePersonalizingDone = useCallback(() => {
    setShowPersonalizing(false);
    navigate("/", { state: { refreshPicks: true } });
  }, [navigate]);

  if (!userEmail) {
    return (<div className="app-container py-16 text-center"><p className="text-muted-foreground">Please log in to view your profile.</p></div>);
  }
  if (editing) {
    return <ProfileSetup memberId={memberId} onComplete={handleEditComplete}
      initialData={member ? { dietary_type: member.dietary_type, food_relationship: member.food_relationship, preferred_cuisines: member.preferred_cuisines } : null} />;
  }
  if (showPersonalizing) return <PersonalizingScreen onDone={handlePersonalizingDone} />;
  if (loading) {
    return (<div className="app-container py-16 flex justify-center"><RefreshCw size={24} className="animate-spin text-primary" /></div>);
  }

  return (
    <div className="app-container py-8 sm:py-12 max-w-lg mx-auto px-6" data-testid="profile-page">
      <div className="text-center mb-10">
        <div className="w-16 h-16 rounded-full bg-primary/10 flex items-center justify-center mx-auto mb-4">
          <UserCircle size={32} className="text-primary" strokeWidth={1.5} />
        </div>
        <h1 className="text-2xl sm:text-3xl font-bold text-foreground" style={{ fontFamily: 'serif' }}>{userName || "Your Profile"}</h1>
        <p className="text-sm text-muted-foreground mt-1">{userEmail}</p>
      </div>

      {member?.preferences_completed ? (
        <div className="space-y-4">
          <div className="bg-white rounded-2xl border border-border/40 p-5" data-testid="profile-diet-card">
            <p className="text-xs text-muted-foreground uppercase tracking-wide mb-1">I prefer</p>
            <p className="text-lg font-semibold text-foreground">{dietLabels[member.dietary_type] || member.dietary_type}</p>
          </div>
          <div className="bg-white rounded-2xl border border-border/40 p-5" data-testid="profile-food-rel-card">
            <p className="text-xs text-muted-foreground uppercase tracking-wide mb-1">My relationship with food</p>
            <p className="text-lg font-semibold text-foreground">{foodRelLabels[member.food_relationship] || member.food_relationship}</p>
          </div>
          <div className="bg-white rounded-2xl border border-border/40 p-5" data-testid="profile-cuisines-card">
            <p className="text-xs text-muted-foreground uppercase tracking-wide mb-2">Cuisines I love</p>
            {member.preferred_cuisines?.length > 0 ? (
              <div className="flex flex-wrap gap-2">
                {member.preferred_cuisines.map((c) => (
                  <span key={c} className="px-3 py-1 rounded-full bg-primary/10 text-primary text-sm font-medium">{cuisineLabels[c] || c}</span>
                ))}
              </div>
            ) : <p className="text-muted-foreground text-sm">No cuisines selected</p>}
          </div>
          <Button onClick={() => setEditing(true)} className="w-full rounded-2xl py-5 text-base gap-2 mt-6" variant="outline" data-testid="profile-edit-btn">
            <Pencil size={16} />Edit Preferences
          </Button>
        </div>
      ) : (
        <div className="text-center py-8">
          <p className="text-muted-foreground mb-4">You haven't set up your preferences yet.</p>
          <Button onClick={() => setEditing(true)} className="rounded-2xl px-8 py-5 text-base gap-2" data-testid="profile-setup-btn">
            <Sparkles size={16} />Set Up Preferences
          </Button>
        </div>
      )}
    </div>
  );
};

export default ProfilePage;
export { ProfileSetup, PersonalizingScreen };

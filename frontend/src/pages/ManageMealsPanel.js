import { useState, useEffect, useRef } from "react";
import axios from "axios";
import { toast } from "sonner";
import {
  Search, Edit3, Trash2, Eye, EyeOff, ImagePlus, X,
  Loader2, Check, RefreshCw, ChevronDown, ChevronUp
} from "lucide-react";
import { Button } from "../components/ui/button";

const API = process.env.REACT_APP_BACKEND_URL;

const ManageMealsPanel = ({ adminToken }) => {
  const [meals, setMeals] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [editingId, setEditingId] = useState(null);
  const [editData, setEditData] = useState({});
  const [saving, setSaving] = useState(false);
  const [expandedId, setExpandedId] = useState(null);

  const fetchMeals = async () => {
    setLoading(true);
    try {
      const res = await axios.get(`${API}/api/admin/dishes?token=${adminToken}`);
      if (res.data.success) setMeals(res.data.dishes);
    } catch (err) { toast.error("Failed to load meals"); }
    setLoading(false);
  };

  useEffect(() => { fetchMeals(); }, []);

  // ── Toggle active ──
  const toggleActive = async (mealId) => {
    try {
      const res = await axios.patch(`${API}/api/admin/dishes/${mealId}/toggle-active?token=${adminToken}`);
      if (res.data.success) {
        setMeals(prev => prev.map(m => m.meal_id === mealId ? { ...m, is_active: res.data.is_active } : m));
        toast.success(res.data.is_active ? "Meal activated" : "Meal deactivated");
      }
    } catch (err) { toast.error("Failed to toggle"); }
  };

  // ── Delete ──
  const deleteMeal = async (meal) => {
    if (!window.confirm(`Permanently delete "${meal.meal_name}"? This cannot be undone.`)) return;
    try {
      const res = await axios.delete(`${API}/api/admin/dishes/${meal.meal_id}?token=${adminToken}`);
      if (res.data.success) {
        setMeals(prev => prev.filter(m => m.meal_id !== meal.meal_id));
        toast.success(res.data.message);
      }
    } catch (err) { toast.error("Failed to delete"); }
  };

  // ── Edit ──
  const startEdit = (meal) => {
    setEditingId(meal.meal_id);
    setEditData({
      meal_name: meal.meal_name || "",
      primary_meal_type: meal.primary_meal_type || "Lunch",
      secondary_meal_type: meal.secondary_meal_type || "",
      diet_type: meal.diet_type || "Veg",
      is_gluten_free: meal.is_gluten_free || false,
      calories: meal.calories || 0,
      protein: meal.protein || 0,
      prep_time_min: meal.prep_time_min || 30,
      cuisine: meal.cuisine || "Indian",
      base: meal.base || "Other",
      complexity: meal.complexity || "Easy",
      notes: meal.notes || "",
      ingredients: (meal.ingredients || []).join("\n"),
      steps: (meal.steps || []).join("\n"),
    });
    setExpandedId(meal.meal_id);
  };

  const saveEdit = async (mealId) => {
    setSaving(true);
    try {
      const payload = { ...editData };
      payload.ingredients = payload.ingredients.split("\n").filter(l => l.trim());
      payload.steps = payload.steps.split("\n").filter(l => l.trim());
      payload.calories = parseInt(payload.calories) || 0;
      payload.protein = parseInt(payload.protein) || 0;
      payload.prep_time_min = parseInt(payload.prep_time_min) || 30;
      if (!payload.secondary_meal_type) payload.secondary_meal_type = null;

      const res = await axios.put(`${API}/api/admin/dishes/${mealId}?token=${adminToken}`, payload);
      if (res.data.success) {
        setMeals(prev => prev.map(m => m.meal_id === mealId ? { ...m, ...res.data.meal } : m));
        setEditingId(null);
        toast.success("Meal updated");
      }
    } catch (err) { toast.error("Failed to save"); }
    setSaving(false);
  };

  // ── Replace image ──
  const replaceImage = async (mealId, file) => {
    if (!file) return;
    try {
      const fd = new FormData();
      fd.append("file", file);
      const res = await axios.post(`${API}/api/admin/bulk-upload-image?token=${adminToken}&meal_id=${mealId}`, fd);
      if (res.data.success) {
        setMeals(prev => prev.map(m => m.meal_id === mealId ? { ...m, image_url: res.data.image_url } : m));
        // Also update the image_url in DB
        await axios.put(`${API}/api/admin/dishes/${mealId}?token=${adminToken}`, {});
        toast.success("Image replaced");
      }
    } catch (err) { toast.error("Image upload failed"); }
  };

  // ── Filter ──
  const filtered = meals.filter(m => {
    if (!search) return true;
    const q = search.toLowerCase();
    return m.meal_name?.toLowerCase().includes(q) || m.meal_id?.toLowerCase().includes(q) || m.diet_type?.toLowerCase().includes(q);
  });

  // Sort: active first, then alphabetical
  const sorted = [...filtered].sort((a, b) => {
    const aActive = a.is_active !== false ? 0 : 1;
    const bActive = b.is_active !== false ? 0 : 1;
    if (aActive !== bActive) return aActive - bActive;
    return (a.meal_name || "").localeCompare(b.meal_name || "");
  });

  if (loading) {
    return <div className="flex items-center justify-center py-20"><Loader2 size={24} className="animate-spin text-primary" /></div>;
  }

  return (
    <div className="space-y-4" data-testid="manage-meals-panel">
      {/* Header */}
      <div className="flex items-center gap-3 flex-wrap">
        <div className="relative flex-1 min-w-[200px]">
          <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground" />
          <input type="text" placeholder="Search meals..." value={search} onChange={e => setSearch(e.target.value)}
            className="w-full pl-9 pr-3 py-2 text-sm border border-border rounded-xl bg-white" data-testid="manage-search" />
        </div>
        <Button size="sm" variant="outline" onClick={fetchMeals} className="gap-1 text-xs h-9">
          <RefreshCw size={12} />Refresh
        </Button>
        <span className="text-xs text-muted-foreground">{sorted.length} of {meals.length} meals</span>
      </div>

      {/* Meal List */}
      <div className="space-y-2">
        {sorted.map(meal => {
          const isActive = meal.is_active !== false;
          const isEditing = editingId === meal.meal_id;
          const isExpanded = expandedId === meal.meal_id;

          return (
            <div key={meal.meal_id}
              className={`bg-white rounded-xl border overflow-hidden transition-all ${!isActive ? "opacity-60 border-red-200" : "border-border/40"}`}
              data-testid={`manage-meal-${meal.meal_id}`}>

              {/* Row */}
              <div className="flex items-center gap-3 p-3">
                {/* Image */}
                <div className="w-14 h-14 rounded-lg overflow-hidden flex-shrink-0 bg-muted/30 relative group">
                  <img src={`${API}${meal.image_url}`} alt="" className="w-full h-full object-cover"
                    onError={e => { e.target.src = "https://images.unsplash.com/photo-1546069901-ba9599a7e63c?w=100"; }} />
                  <label className="absolute inset-0 bg-black/50 flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity cursor-pointer">
                    <ImagePlus size={14} className="text-white" />
                    <input type="file" accept="image/jpeg,image/png" className="hidden"
                      onChange={e => replaceImage(meal.meal_id, e.target.files[0])} data-testid={`replace-img-${meal.meal_id}`} />
                  </label>
                </div>

                {/* Info */}
                <div className="flex-1 min-w-0">
                  <p className="font-semibold text-sm truncate">{meal.meal_name}</p>
                  <div className="flex gap-1.5 mt-0.5 flex-wrap">
                    <span className="text-[10px] px-1.5 py-0.5 rounded-full bg-blue-100 text-blue-700">{meal.primary_meal_type}</span>
                    <span className={`text-[10px] px-1.5 py-0.5 rounded-full ${
                      meal.diet_type === "Veg" ? "bg-green-100 text-green-700" :
                      meal.diet_type === "Non-Veg" ? "bg-red-100 text-red-700" :
                      meal.diet_type === "Egg" ? "bg-amber-100 text-amber-700" : "bg-green-100 text-green-700"
                    }`}>{meal.diet_type || "Veg"}</span>
                    <span className="text-[10px] text-muted-foreground">{meal.calories} kcal</span>
                    {!isActive && <span className="text-[10px] px-1.5 py-0.5 rounded-full bg-red-100 text-red-600 font-medium">Deactivated</span>}
                  </div>
                </div>

                {/* Actions */}
                <div className="flex gap-1 flex-shrink-0">
                  <Button size="sm" variant="ghost" onClick={() => { setExpandedId(isExpanded ? null : meal.meal_id); if (!isExpanded) startEdit(meal); }}
                    className="h-8 w-8 p-0" data-testid={`edit-btn-${meal.meal_id}`}>
                    <Edit3 size={14} className="text-muted-foreground" />
                  </Button>
                  <Button size="sm" variant="ghost" onClick={() => toggleActive(meal.meal_id)}
                    className="h-8 w-8 p-0" data-testid={`toggle-btn-${meal.meal_id}`}>
                    {isActive ? <EyeOff size={14} className="text-amber-500" /> : <Eye size={14} className="text-green-500" />}
                  </Button>
                  <Button size="sm" variant="ghost" onClick={() => deleteMeal(meal)}
                    className="h-8 w-8 p-0" data-testid={`delete-btn-${meal.meal_id}`}>
                    <Trash2 size={14} className="text-red-400" />
                  </Button>
                </div>
              </div>

              {/* Expanded Edit Form */}
              {isExpanded && isEditing && (
                <div className="px-4 py-4 border-t border-border/20 bg-muted/10 space-y-3">
                  <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
                    <div>
                      <label className="text-[10px] text-muted-foreground block mb-0.5">Meal Name</label>
                      <input className="w-full text-xs border border-border rounded-lg px-2.5 py-1.5 bg-white"
                        value={editData.meal_name} onChange={e => setEditData(p => ({ ...p, meal_name: e.target.value }))} />
                    </div>
                    <div>
                      <label className="text-[10px] text-muted-foreground block mb-0.5">Primary Type</label>
                      <select className="w-full text-xs border border-border rounded-lg px-2.5 py-1.5 bg-white"
                        value={editData.primary_meal_type} onChange={e => setEditData(p => ({ ...p, primary_meal_type: e.target.value }))}>
                        <option>Breakfast</option><option>Lunch</option><option>Dinner</option>
                      </select>
                    </div>
                    <div>
                      <label className="text-[10px] text-muted-foreground block mb-0.5">Secondary Type</label>
                      <select className="w-full text-xs border border-border rounded-lg px-2.5 py-1.5 bg-white"
                        value={editData.secondary_meal_type || ""} onChange={e => setEditData(p => ({ ...p, secondary_meal_type: e.target.value }))}>
                        <option value="">None</option><option>Breakfast</option><option>Lunch</option><option>Dinner</option>
                      </select>
                    </div>
                    <div>
                      <label className="text-[10px] text-muted-foreground block mb-0.5">Diet Type</label>
                      <select className="w-full text-xs border border-border rounded-lg px-2.5 py-1.5 bg-white"
                        value={editData.diet_type} onChange={e => setEditData(p => ({ ...p, diet_type: e.target.value }))}>
                        <option>Veg</option><option>Non-Veg</option><option>Egg</option><option>Vegan</option>
                      </select>
                    </div>
                    <div>
                      <label className="text-[10px] text-muted-foreground block mb-0.5">Calories</label>
                      <input type="number" className="w-full text-xs border border-border rounded-lg px-2.5 py-1.5 bg-white"
                        value={editData.calories} onChange={e => setEditData(p => ({ ...p, calories: e.target.value }))} />
                    </div>
                    <div>
                      <label className="text-[10px] text-muted-foreground block mb-0.5">Protein (g)</label>
                      <input type="number" className="w-full text-xs border border-border rounded-lg px-2.5 py-1.5 bg-white"
                        value={editData.protein} onChange={e => setEditData(p => ({ ...p, protein: e.target.value }))} />
                    </div>
                    <div>
                      <label className="text-[10px] text-muted-foreground block mb-0.5">Prep Time (min)</label>
                      <input type="number" className="w-full text-xs border border-border rounded-lg px-2.5 py-1.5 bg-white"
                        value={editData.prep_time_min} onChange={e => setEditData(p => ({ ...p, prep_time_min: e.target.value }))} />
                    </div>
                    <div>
                      <label className="text-[10px] text-muted-foreground block mb-0.5">Cuisine</label>
                      <input className="w-full text-xs border border-border rounded-lg px-2.5 py-1.5 bg-white"
                        value={editData.cuisine} onChange={e => setEditData(p => ({ ...p, cuisine: e.target.value }))} />
                    </div>
                    <div>
                      <label className="text-[10px] text-muted-foreground block mb-0.5">Base</label>
                      <select className="w-full text-xs border border-border rounded-lg px-2.5 py-1.5 bg-white"
                        value={editData.base} onChange={e => setEditData(p => ({ ...p, base: e.target.value }))}>
                        <option>Rice</option><option>Roti</option><option>Other</option>
                      </select>
                    </div>
                  </div>

                  <div>
                    <label className="text-[10px] text-muted-foreground block mb-0.5">Notes</label>
                    <input className="w-full text-xs border border-border rounded-lg px-2.5 py-1.5 bg-white"
                      value={editData.notes} onChange={e => setEditData(p => ({ ...p, notes: e.target.value }))} />
                  </div>

                  <div>
                    <label className="text-[10px] text-muted-foreground block mb-0.5">Ingredients (one per line)</label>
                    <textarea className="w-full text-xs border border-border rounded-lg px-2.5 py-1.5 bg-white resize-none" rows={4}
                      value={editData.ingredients} onChange={e => setEditData(p => ({ ...p, ingredients: e.target.value }))} />
                  </div>

                  <div>
                    <label className="text-[10px] text-muted-foreground block mb-0.5">Steps (one per line)</label>
                    <textarea className="w-full text-xs border border-border rounded-lg px-2.5 py-1.5 bg-white resize-none" rows={4}
                      value={editData.steps} onChange={e => setEditData(p => ({ ...p, steps: e.target.value }))} />
                  </div>

                  <div className="flex gap-2 justify-end">
                    <Button size="sm" variant="outline" onClick={() => { setEditingId(null); setExpandedId(null); }}
                      className="text-xs h-8 px-4">Cancel</Button>
                    <Button size="sm" onClick={() => saveEdit(meal.meal_id)} disabled={saving}
                      className="text-xs h-8 px-4 gap-1" data-testid={`save-btn-${meal.meal_id}`}>
                      {saving ? <Loader2 size={12} className="animate-spin" /> : <Check size={12} />}Save
                    </Button>
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>

      {sorted.length === 0 && (
        <div className="text-center py-12 text-muted-foreground text-sm">
          {search ? "No meals match your search" : "No meals in database"}
        </div>
      )}
    </div>
  );
};

export default ManageMealsPanel;

import { useState, useEffect, useCallback, useRef } from "react";
import axios from "axios";
import { toast } from "sonner";
import {
  Upload, RefreshCw, Check, X, Edit3, Image, Loader2,
  Trash2, AlertTriangle, CheckCircle2, Sparkles, Eye,
  Save, Square, CheckSquare, ArrowLeft, MessageSquare
} from "lucide-react";
import { Button } from "../components/ui/button";

const API = process.env.REACT_APP_BACKEND_URL;
const STORAGE_KEY = "bulkUploadPipeline";

const BulkUploadPanel = ({ adminToken }) => {
  // Pipeline: "upload" | "processing" | "review"
  const [phase, setPhase] = useState("upload");
  const [meals, setMeals] = useState([]);
  const [mealStatus, setMealStatus] = useState({}); // { mealId: { details, images, selectedImage, detailsLoading, imagesLoading, prompt, error } }
  const [selectedForInsert, setSelectedForInsert] = useState({});
  const [inserting, setInserting] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [feedbackId, setFeedbackId] = useState(null);
  const [feedbackText, setFeedbackText] = useState("");
  const pipelineRunning = useRef(false);

  // Restore from localStorage
  useEffect(() => {
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      if (saved) {
        const p = JSON.parse(saved);
        if (p.meals?.length > 0) {
          setMeals(p.meals);
          // Restore status without base64 images
          const restored = {};
          Object.keys(p.mealStatus || {}).forEach(k => {
            const s = p.mealStatus[k];
            restored[k] = {
              ...s,
              detailsLoading: false,
              imagesLoading: false,
              // Clear base64 from images to keep localStorage small
              images: (s.images || []).map(img => ({ url: img.url, filename: img.filename, quality: img.quality })),
              selectedImage: s.selectedImage ? { url: s.selectedImage.url, filename: s.selectedImage.filename } : null
            };
          });
          setMealStatus(restored);
          setSelectedForInsert(p.selectedForInsert || {});
          setPhase(p.phase || "processing");
          toast.info("Resumed previous session");
        }
      }
    } catch (e) { /* ignore */ }
  }, []);

  // Persist state
  const saveState = useCallback(() => {
    try {
      const clean = {};
      Object.keys(mealStatus).forEach(k => {
        const s = mealStatus[k];
        clean[k] = {
          ...s,
          detailsLoading: false,
          imagesLoading: false,
          images: (s.images || []).map(img => ({ url: img.url, filename: img.filename, quality: img.quality })),
          selectedImage: s.selectedImage ? { url: s.selectedImage.url, filename: s.selectedImage.filename } : null
        };
      });
      localStorage.setItem(STORAGE_KEY, JSON.stringify({ meals, mealStatus: clean, selectedForInsert, phase }));
    } catch (e) { /* quota */ }
  }, [meals, mealStatus, selectedForInsert, phase]);

  useEffect(() => { if (meals.length > 0) saveState(); }, [meals, mealStatus, selectedForInsert, phase, saveState]);

  const clearAll = () => {
    pipelineRunning.current = false;
    setMeals([]); setMealStatus({}); setSelectedForInsert({});
    setPhase("upload"); setEditingId(null); setFeedbackId(null);
    localStorage.removeItem(STORAGE_KEY);
    toast.success("Cleared all data");
  };

  const deleteMeal = (mealId) => {
    setMeals(prev => prev.filter(m => m.meal_id !== mealId));
    setMealStatus(prev => { const n = { ...prev }; delete n[mealId]; return n; });
    setSelectedForInsert(prev => { const n = { ...prev }; delete n[mealId]; return n; });
  };

  const updateDetail = (mealId, field, value) => {
    setMealStatus(prev => ({
      ...prev,
      [mealId]: { ...prev[mealId], details: { ...prev[mealId]?.details, [field]: value } }
    }));
  };

  // ── Upload Excel ──
  const handleUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append("file", file);
      const res = await axios.post(`${API}/api/admin/bulk-upload?token=${adminToken}`, fd);
      if (res.data.success && res.data.meals.length > 0) {
        const parsedMeals = res.data.meals;
        setMeals(parsedMeals);
        setMealStatus({});
        setSelectedForInsert({});
        toast.success(`Parsed ${res.data.count} meals`);
        setPhase("processing");
        // Auto-start pipeline
        setTimeout(() => runPipeline(parsedMeals), 500);
      } else {
        toast.error("No valid meals found in file");
      }
    } catch (err) { toast.error("Failed to parse file"); }
    setUploading(false);
    e.target.value = "";
  };

  // ── Auto Pipeline: Details → Images for each meal sequentially ──
  const runPipeline = async (mealsList) => {
    if (pipelineRunning.current) return;
    pipelineRunning.current = true;

    for (const meal of mealsList) {
      if (!pipelineRunning.current) break;
      if (meal.is_duplicate) continue;
      const id = meal.meal_id;

      // Skip if already has details + images
      const current = mealStatus[id];
      if (current?.details && current?.images?.length > 0) continue;

      // Step A: Generate details
      if (!current?.details) {
        setMealStatus(prev => ({ ...prev, [id]: { ...prev[id], detailsLoading: true } }));
        try {
          const res = await axios.post(`${API}/api/admin/bulk-generate-details?token=${adminToken}`, meal);
          if (res.data.success) {
            setMealStatus(prev => ({ ...prev, [id]: { ...prev[id], details: res.data.meal, detailsLoading: false } }));
          }
        } catch (err) {
          setMealStatus(prev => ({ ...prev, [id]: { ...prev[id], detailsLoading: false, error: "Details generation failed" } }));
          continue;
        }
      }

      if (!pipelineRunning.current) break;

      // Step B: Generate image prompt
      let prompt = "";
      try {
        const promptRes = await axios.post(
          `${API}/api/admin/bulk-generate-image-prompt?token=${adminToken}&meal_name=${encodeURIComponent(meal.meal_name)}`
        );
        if (promptRes.data.success) {
          prompt = promptRes.data.prompt;
          setMealStatus(prev => ({ ...prev, [id]: { ...prev[id], prompt } }));
        }
      } catch (err) { /* use default */ }

      if (!pipelineRunning.current) break;

      // Step C: Generate 2 images + quality check
      setMealStatus(prev => ({ ...prev, [id]: { ...prev[id], imagesLoading: true } }));
      try {
        const res = await axios.post(
          `${API}/api/admin/bulk-generate-image?token=${adminToken}&meal_id=${id}&meal_name=${encodeURIComponent(meal.meal_name)}&image_prompt=${encodeURIComponent(prompt)}`
        );
        if (res.data.success) {
          setMealStatus(prev => ({
            ...prev,
            [id]: { ...prev[id], images: res.data.images, imagesLoading: false, retried: res.data.retried }
          }));
        }
      } catch (err) {
        setMealStatus(prev => ({ ...prev, [id]: { ...prev[id], imagesLoading: false, error: "Image generation failed" } }));
      }
    }

    pipelineRunning.current = false;
  };

  // ── Regenerate images for a single meal ──
  const regenerateImages = async (meal, feedback = "") => {
    const id = meal.meal_id;
    const prompt = mealStatus[id]?.prompt || "";
    setMealStatus(prev => ({ ...prev, [id]: { ...prev[id], imagesLoading: true, selectedImage: null } }));
    try {
      const res = await axios.post(
        `${API}/api/admin/bulk-generate-image?token=${adminToken}&meal_id=${id}&meal_name=${encodeURIComponent(meal.meal_name)}&image_prompt=${encodeURIComponent(prompt)}&user_feedback=${encodeURIComponent(feedback)}`
      );
      if (res.data.success) {
        setMealStatus(prev => ({
          ...prev,
          [id]: { ...prev[id], images: res.data.images, imagesLoading: false, selectedImage: null }
        }));
        toast.success(`New images for ${meal.meal_name}`);
      }
    } catch (err) {
      setMealStatus(prev => ({ ...prev, [id]: { ...prev[id], imagesLoading: false } }));
      toast.error("Regeneration failed");
    }
    setFeedbackId(null);
    setFeedbackText("");
  };

  // ── Regenerate details for a single meal ──
  const regenerateDetails = async (meal) => {
    const id = meal.meal_id;
    setMealStatus(prev => ({ ...prev, [id]: { ...prev[id], detailsLoading: true } }));
    try {
      const res = await axios.post(`${API}/api/admin/bulk-generate-details?token=${adminToken}`, meal);
      if (res.data.success) {
        setMealStatus(prev => ({ ...prev, [id]: { ...prev[id], details: res.data.meal, detailsLoading: false } }));
        toast.success(`Details regenerated for ${meal.meal_name}`);
      }
    } catch (err) {
      setMealStatus(prev => ({ ...prev, [id]: { ...prev[id], detailsLoading: false } }));
      toast.error("Failed to regenerate details");
    }
  };

  const selectImage = async (mealId, imgIdx) => {
    const img = mealStatus[mealId]?.images?.[imgIdx];
    if (!img) return;
    setMealStatus(prev => ({ ...prev, [mealId]: { ...prev[mealId], selectedImage: img } }));
    try {
      await axios.post(`${API}/api/admin/bulk-save-image?token=${adminToken}&meal_id=${mealId}&selected_filename=${encodeURIComponent(img.filename)}`);
    } catch (err) { /* non-critical */ }
  };

  // ── Insert ──
  const toggleSelect = (id) => setSelectedForInsert(prev => ({ ...prev, [id]: !prev[id] }));

  const toggleSelectAll = () => {
    const eligible = meals.filter(m => mealStatus[m.meal_id]?.details);
    const allSelected = eligible.every(m => selectedForInsert[m.meal_id]);
    const newState = {};
    eligible.forEach(m => { newState[m.meal_id] = !allSelected; });
    setSelectedForInsert(prev => ({ ...prev, ...newState }));
  };

  const handleInsert = async () => {
    const toInsert = meals
      .filter(m => selectedForInsert[m.meal_id] && mealStatus[m.meal_id]?.details)
      .map(m => {
        const data = { ...mealStatus[m.meal_id].details };
        if (mealStatus[m.meal_id]?.selectedImage) data.image_url = `/api/images/${m.meal_id}.jpg`;
        return data;
      });
    if (toInsert.length === 0) { toast.error("No meals selected"); return; }
    setInserting(true);
    try {
      const res = await axios.post(`${API}/api/admin/bulk-insert?token=${adminToken}`, toInsert);
      if (res.data.success) {
        toast.success(res.data.message);
        clearAll();
      }
    } catch (err) { toast.error("Failed to insert"); }
    setInserting(false);
  };

  // ── Computed ──
  const detailsDone = meals.filter(m => mealStatus[m.meal_id]?.details).length;
  const imagesDone = meals.filter(m => mealStatus[m.meal_id]?.images?.length > 0).length;
  const anyLoading = meals.some(m => mealStatus[m.meal_id]?.detailsLoading || mealStatus[m.meal_id]?.imagesLoading);
  const selectedCount = Object.values(selectedForInsert).filter(Boolean).length;

  // ── Unified Meal Card ──
  const MealCard = ({ meal }) => {
    const id = meal.meal_id;
    const s = mealStatus[id] || {};
    const isEditing = editingId === id;
    const isFeedback = feedbackId === id;
    const d = s.details;
    const imgs = s.images;
    const selected = s.selectedImage;

    return (
      <div className={`bg-white rounded-2xl border shadow-sm overflow-hidden transition-all ${s.error ? "border-red-200" : d ? "border-border/40" : "border-border/20"}`} data-testid={`meal-card-${id}`}>
        {/* Header */}
        <div className="px-4 pt-4 pb-2">
          <div className="flex items-center justify-between">
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2">
                <p className="font-semibold text-sm truncate">{meal.meal_name}</p>
                {meal.is_duplicate && <span className="text-[10px] bg-amber-100 text-amber-700 px-1.5 py-0.5 rounded-full font-medium flex-shrink-0">In DB</span>}
              </div>
              {meal.components && meal.components !== meal.meal_name && (
                <p className="text-xs text-muted-foreground mt-0.5">{meal.components}</p>
              )}
            </div>
            <Button size="sm" variant="ghost" onClick={() => deleteMeal(id)} className="text-red-400 hover:text-red-600 hover:bg-red-50 h-8 w-8 p-0" data-testid={`delete-${id}`}>
              <Trash2 size={14} />
            </Button>
          </div>
        </div>

        {/* Details Loading */}
        {s.detailsLoading && (
          <div className="px-4 py-6 flex items-center justify-center gap-2">
            <Loader2 size={18} className="animate-spin text-primary" />
            <span className="text-sm text-muted-foreground">Generating meal details...</span>
          </div>
        )}

        {/* Error */}
        {s.error && !s.detailsLoading && (
          <div className="px-4 py-3 bg-red-50 flex items-center gap-2">
            <AlertTriangle size={14} className="text-red-500" />
            <span className="text-xs text-red-600">{s.error}</span>
            <Button size="sm" variant="ghost" onClick={() => regenerateDetails(meal)} className="text-xs text-red-600 ml-auto h-6 px-2">
              <RefreshCw size={10} className="mr-1" />Retry
            </Button>
          </div>
        )}

        {/* Details Section */}
        {d && !s.detailsLoading && (
          <div className="px-4 pb-3 space-y-3">
            {/* Quick stats row */}
            <div className="flex gap-1.5 flex-wrap">
              {[
                { label: d.primary_meal_type, color: "bg-blue-50 text-blue-700" },
                { label: d.base, color: "bg-purple-50 text-purple-700" },
                { label: `${d.calories} kcal`, color: "bg-orange-50 text-orange-700" },
                { label: `${d.protein}g protein`, color: "bg-green-50 text-green-700" },
                { label: `${d.prep_time_min} min`, color: "bg-slate-100 text-slate-600" },
              ].map((tag, i) => (
                <span key={i} className={`text-[10px] font-medium px-2 py-0.5 rounded-full ${tag.color}`}>{tag.label}</span>
              ))}
              {d.ai_verified && (
                <span className="text-[10px] font-medium px-2 py-0.5 rounded-full bg-green-50 text-green-700 flex items-center gap-0.5">
                  <CheckCircle2 size={8} />Verified
                </span>
              )}
            </div>

            {/* Expandable details */}
            {isEditing && (
              <div className="space-y-3 border-t border-border/20 pt-3">
                <div className="grid grid-cols-3 sm:grid-cols-6 gap-2">
                  {[
                    { label: "Type", field: "primary_meal_type" },
                    { label: "Base", field: "base" },
                    { label: "Cuisine", field: "cuisine" },
                    { label: "Calories", field: "calories" },
                    { label: "Protein", field: "protein" },
                    { label: "Prep (min)", field: "prep_time_min" },
                  ].map(({ label, field }) => (
                    <div key={field} className="bg-muted/20 rounded-lg p-2">
                      <p className="text-[10px] text-muted-foreground mb-0.5">{label}</p>
                      <input className="w-full text-xs font-medium bg-white border border-border rounded px-1.5 py-1"
                        value={d[field] ?? ""}
                        onChange={(e) => updateDetail(id, field, ["calories", "protein", "prep_time_min"].includes(field) ? parseInt(e.target.value) || 0 : e.target.value)} />
                    </div>
                  ))}
                </div>
                <div>
                  <p className="text-[10px] text-muted-foreground mb-1 font-medium">Ingredients</p>
                  <textarea className="w-full text-xs bg-white border border-border rounded-lg px-3 py-2 resize-none" rows={3}
                    value={(d.ingredients || []).join("\n")}
                    onChange={(e) => updateDetail(id, "ingredients", e.target.value.split("\n").filter(l => l.trim()))} />
                </div>
                <div>
                  <p className="text-[10px] text-muted-foreground mb-1 font-medium">Steps</p>
                  <textarea className="w-full text-xs bg-white border border-border rounded-lg px-3 py-2 resize-none" rows={3}
                    value={(d.steps || []).join("\n")}
                    onChange={(e) => updateDetail(id, "steps", e.target.value.split("\n").filter(l => l.trim()))} />
                </div>
              </div>
            )}

            {/* Detail action buttons */}
            <div className="flex gap-1.5">
              <button onClick={() => setEditingId(isEditing ? null : id)}
                className="text-[11px] text-primary hover:underline flex items-center gap-1" data-testid={`edit-${id}`}>
                <Edit3 size={10} />{isEditing ? "Done editing" : "Edit details"}
              </button>
              <span className="text-border">|</span>
              <button onClick={() => regenerateDetails(meal)}
                className="text-[11px] text-muted-foreground hover:text-primary flex items-center gap-1" data-testid={`regen-details-${id}`}>
                <RefreshCw size={10} />Regenerate
              </button>
            </div>
          </div>
        )}

        {/* Image Loading */}
        {s.imagesLoading && (
          <div className="px-4 py-6 bg-muted/5 flex items-center justify-center gap-2 border-t border-border/10">
            <Loader2 size={18} className="animate-spin text-primary" />
            <span className="text-sm text-muted-foreground">Generating images & quality check...</span>
          </div>
        )}

        {/* Images Section */}
        {imgs && imgs.length > 0 && !s.imagesLoading && (
          <div className="px-4 pb-4 space-y-3 border-t border-border/10 pt-3">
            {/* Two images side by side */}
            <div className="grid grid-cols-2 gap-2.5">
              {imgs.map((img, idx) => {
                const isSelected = selected?.filename === img.filename;
                const score = img.quality?.overall || 0;
                return (
                  <div key={idx}
                    onClick={() => selectImage(id, idx)}
                    className={`relative rounded-xl overflow-hidden cursor-pointer border-2 transition-all
                      ${isSelected ? "border-green-500 ring-2 ring-green-200 scale-[1.02]" : "border-transparent hover:border-primary/30"}`}
                    data-testid={`img-pick-${id}-${idx}`}
                  >
                    <img
                      src={img.base64 ? `data:image/jpeg;base64,${img.base64}` : `${API}${img.url}`}
                      alt={`Option ${idx + 1}`}
                      className="w-full aspect-square object-cover"
                    />
                    {isSelected && (
                      <div className="absolute top-1.5 right-1.5 w-5 h-5 bg-green-500 rounded-full flex items-center justify-center shadow">
                        <Check size={12} className="text-white" />
                      </div>
                    )}
                    {score > 0 && (
                      <div className={`absolute bottom-1.5 left-1.5 text-[9px] font-bold px-1.5 py-0.5 rounded-full shadow backdrop-blur-sm
                        ${score >= 8 ? "bg-green-500/90 text-white" : score >= 6 ? "bg-amber-500/90 text-white" : "bg-red-500/90 text-white"}`}>
                        {score}/10
                      </div>
                    )}
                  </div>
                );
              })}
            </div>

            {/* App card preview */}
            {selected && (
              <div className="bg-muted/10 rounded-xl p-3">
                <p className="text-[10px] text-muted-foreground mb-2 font-medium flex items-center gap-1"><Eye size={10} />How it looks in the app</p>
                <div className="w-44 mx-auto bg-white rounded-2xl shadow-sm border border-border/30 overflow-hidden">
                  <img src={selected.base64 ? `data:image/jpeg;base64,${selected.base64}` : `${API}${selected.url}`} alt="Preview" className="w-full h-24 object-cover" />
                  <div className="p-2">
                    <p className="text-[11px] font-semibold truncate">{meal.meal_name}</p>
                    <div className="flex gap-2 mt-0.5 text-[9px] text-muted-foreground">
                      <span>{d?.calories} kcal</span>
                      <span>{d?.protein}g</span>
                      <span>{d?.prep_time_min} min</span>
                    </div>
                  </div>
                </div>
              </div>
            )}

            {/* Image actions */}
            <div className="flex gap-2">
              <Button size="sm" variant="outline" onClick={() => regenerateImages(meal)} className="gap-1 text-xs flex-1 h-8" data-testid={`regen-img-${id}`}>
                <RefreshCw size={10} />New images
              </Button>
              <Button size="sm" variant="outline" onClick={() => { setFeedbackId(isFeedback ? null : id); setFeedbackText(""); }}
                className="gap-1 text-xs h-8" data-testid={`feedback-btn-${id}`}>
                <MessageSquare size={10} />Feedback
              </Button>
            </div>

            {isFeedback && (
              <div className="flex gap-2">
                <input type="text" placeholder="e.g., bhindi looks too raw, roti should be folded..."
                  value={feedbackText} onChange={(e) => setFeedbackText(e.target.value)}
                  className="flex-1 text-xs px-3 py-2 border border-border rounded-lg bg-background"
                  data-testid={`feedback-input-${id}`} />
                <Button size="sm" onClick={() => regenerateImages(meal, feedbackText)} disabled={!feedbackText.trim()} className="text-xs h-8 px-3" data-testid={`feedback-go-${id}`}>
                  Go
                </Button>
              </div>
            )}

            {/* Prompt peek */}
            {s.prompt && (
              <details className="text-[10px]">
                <summary className="text-muted-foreground cursor-pointer hover:text-foreground">View AI prompt</summary>
                <p className="mt-1 text-muted-foreground bg-muted/10 rounded-lg px-3 py-2">{s.prompt}</p>
              </details>
            )}
          </div>
        )}

        {/* Queued state */}
        {!d && !s.detailsLoading && !s.error && !meal.is_duplicate && (
          <div className="px-4 py-4 flex items-center gap-2 text-muted-foreground/50">
            <div className="w-2 h-2 rounded-full bg-muted-foreground/20" />
            <span className="text-xs">Queued</span>
          </div>
        )}
      </div>
    );
  };

  // ── Review Card ──
  const ReviewCard = ({ meal }) => {
    const id = meal.meal_id;
    const s = mealStatus[id] || {};
    const d = s.details;
    const img = s.selectedImage;
    if (!d) return null;

    return (
      <div className={`bg-white rounded-xl border shadow-sm overflow-hidden transition-all
        ${selectedForInsert[id] ? "border-green-300 ring-1 ring-green-100" : "border-border/40"}`}
        data-testid={`review-${id}`}
      >
        <div className="flex items-center gap-3 p-3">
          <button onClick={() => toggleSelect(id)} className="flex-shrink-0" data-testid={`review-check-${id}`}>
            {selectedForInsert[id] ? <CheckSquare size={20} className="text-green-600" /> : <Square size={20} className="text-muted-foreground/40" />}
          </button>
          <div className="w-12 h-12 rounded-lg bg-muted/30 flex-shrink-0 overflow-hidden">
            {img ? (
              <img src={img.base64 ? `data:image/jpeg;base64,${img.base64}` : `${API}${img.url}`} alt="" className="w-full h-full object-cover" />
            ) : (
              <div className="w-full h-full flex items-center justify-center"><AlertTriangle size={14} className="text-amber-400" /></div>
            )}
          </div>
          <div className="flex-1 min-w-0">
            <p className="font-medium text-sm truncate">{d.meal_name}</p>
            <div className="flex gap-2 mt-0.5 text-[10px] text-muted-foreground">
              <span>{d.primary_meal_type}</span>
              <span>{d.calories} kcal</span>
              <span>{d.protein}g</span>
            </div>
            {!img && <p className="text-[10px] text-amber-600 font-medium mt-0.5 flex items-center gap-1"><AlertTriangle size={9} />No image</p>}
          </div>
          <Button size="sm" variant="ghost" onClick={() => deleteMeal(id)} className="text-red-400 hover:text-red-600 hover:bg-red-50 h-8 w-8 p-0" data-testid={`review-del-${id}`}>
            <Trash2 size={14} />
          </Button>
        </div>
      </div>
    );
  };

  // ──────── RENDER ────────
  return (
    <div className="space-y-4" data-testid="bulk-upload-panel">

      {/* ── UPLOAD PHASE ── */}
      {phase === "upload" && (
        <div className="bg-white rounded-2xl shadow-lg p-10 border border-border/40 text-center" data-testid="upload-area">
          <div className="w-16 h-16 rounded-full bg-primary/10 flex items-center justify-center mx-auto mb-4">
            <Upload size={28} className="text-primary" />
          </div>
          <h2 className="text-lg font-semibold mb-1">Upload Meals</h2>
          <p className="text-muted-foreground text-sm mb-1">Upload an Excel file with your meal names</p>
          <p className="text-muted-foreground text-xs mb-6">Just one column needed — e.g., "Bhindi + Daal + Roti"</p>
          <label className="inline-flex items-center gap-2 px-6 py-3 bg-primary text-white rounded-xl cursor-pointer hover:bg-primary/90 transition-colors font-medium text-sm" data-testid="upload-btn">
            <Upload size={16} />{uploading ? "Uploading..." : "Choose Excel File"}
            <input type="file" accept=".xlsx,.xls,.csv" onChange={handleUpload} className="hidden" disabled={uploading} data-testid="bulk-file-input" />
          </label>
        </div>
      )}

      {/* ── PROCESSING PHASE ── */}
      {phase === "processing" && (
        <div className="space-y-4">
          {/* Status bar */}
          <div className="bg-white rounded-xl border border-border/40 p-4 shadow-sm" data-testid="processing-status">
            <div className="flex items-center justify-between flex-wrap gap-2">
              <div>
                <h2 className="text-base font-semibold">{meals.filter(m => !m.is_duplicate).length} Meals</h2>
                <div className="flex gap-3 mt-1 text-xs text-muted-foreground">
                  <span className="flex items-center gap-1"><Sparkles size={10} className="text-primary" />{detailsDone} details</span>
                  <span className="flex items-center gap-1"><Image size={10} className="text-blue-500" />{imagesDone} images</span>
                  {anyLoading && <span className="flex items-center gap-1 text-primary"><Loader2 size={10} className="animate-spin" />Processing...</span>}
                </div>
              </div>
              <div className="flex gap-2">
                {!anyLoading && detailsDone > 0 && (
                  <Button size="sm" onClick={() => { meals.filter(m => mealStatus[m.meal_id]?.details).forEach(m => {
                    if (!selectedForInsert.hasOwnProperty(m.meal_id)) setSelectedForInsert(prev => ({ ...prev, [m.meal_id]: true }));
                  }); setPhase("review"); }} className="gap-1.5 text-xs" data-testid="go-to-review-btn">
                    <Save size={12} />Review & Save
                  </Button>
                )}
              </div>
            </div>
            {/* Progress bar */}
            {anyLoading && (
              <div className="w-full h-1.5 bg-muted/30 rounded-full overflow-hidden mt-3">
                <div className="h-full bg-primary rounded-full transition-all duration-700"
                  style={{ width: `${meals.length > 0 ? Math.round(((detailsDone + imagesDone) / (meals.filter(m => !m.is_duplicate).length * 2)) * 100) : 0}%` }} />
              </div>
            )}
          </div>

          {/* Meal Cards */}
          <div className="space-y-3">
            {meals.map(meal => <MealCard key={meal.meal_id} meal={meal} />)}
          </div>
        </div>
      )}

      {/* ── REVIEW PHASE ── */}
      {phase === "review" && (
        <div className="space-y-4">
          <div className="bg-white rounded-xl border border-border/40 p-4 shadow-sm" data-testid="review-status">
            <div className="flex items-center justify-between flex-wrap gap-2">
              <div>
                <h2 className="text-base font-semibold">Review & Save</h2>
                <p className="text-xs text-muted-foreground mt-0.5">{selectedCount} of {meals.filter(m => mealStatus[m.meal_id]?.details).length} selected</p>
              </div>
              <div className="flex gap-2 flex-wrap">
                <Button size="sm" variant="outline" onClick={() => setPhase("processing")} className="gap-1.5 text-xs">
                  <ArrowLeft size={12} />Back
                </Button>
                <Button size="sm" variant="outline" onClick={toggleSelectAll} className="gap-1.5 text-xs" data-testid="toggle-all-btn">
                  {meals.filter(m => mealStatus[m.meal_id]?.details).every(m => selectedForInsert[m.meal_id])
                    ? <><Square size={12} />Deselect All</>
                    : <><CheckSquare size={12} />Select All</>}
                </Button>
                <Button size="sm" onClick={handleInsert} disabled={inserting || selectedCount === 0} className="gap-1.5 text-xs" data-testid="insert-btn">
                  {inserting ? <><Loader2 size={12} className="animate-spin" />Saving...</> : <><Save size={12} />Add {selectedCount} to DB</>}
                </Button>
              </div>
            </div>
          </div>

          <div className="space-y-2">
            {meals.filter(m => mealStatus[m.meal_id]?.details).map(meal => <ReviewCard key={meal.meal_id} meal={meal} />)}
          </div>

          {meals.filter(m => mealStatus[m.meal_id]?.details && !mealStatus[m.meal_id]?.selectedImage).length > 0 && (
            <div className="bg-amber-50 border border-amber-200 rounded-xl p-3 flex items-start gap-2" data-testid="no-img-warning">
              <AlertTriangle size={14} className="text-amber-500 flex-shrink-0 mt-0.5" />
              <p className="text-xs text-amber-700">{meals.filter(m => mealStatus[m.meal_id]?.details && !mealStatus[m.meal_id]?.selectedImage).length} meal(s) have no image. They'll use a placeholder.</p>
            </div>
          )}
        </div>
      )}

      {/* Clear all */}
      {meals.length > 0 && (
        <div className="text-center pt-2">
          <button onClick={clearAll} className="text-xs text-muted-foreground hover:text-red-500 transition-colors flex items-center gap-1 mx-auto" data-testid="clear-all-btn">
            <X size={12} />Clear all and start over
          </button>
        </div>
      )}
    </div>
  );
};

export default BulkUploadPanel;

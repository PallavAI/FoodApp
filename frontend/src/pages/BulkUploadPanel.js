import { useState, useEffect, useCallback } from "react";
import axios from "axios";
import { toast } from "sonner";
import {
  Upload, RefreshCw, Check, X, Edit3, Image, Loader2,
  ChevronDown, ChevronUp, Trash2, AlertTriangle, CheckCircle2,
  ArrowRight, ArrowLeft, Sparkles, Eye, Save, Square, CheckSquare
} from "lucide-react";
import { Button } from "../components/ui/button";

const API = process.env.REACT_APP_BACKEND_URL;
const STORAGE_KEY = "bulkUploadState";

const STEPS = [
  { id: 1, label: "Upload", icon: Upload },
  { id: 2, label: "Details", icon: Sparkles },
  { id: 3, label: "Images", icon: Image },
  { id: 4, label: "Review", icon: Save },
];

const BulkUploadPanel = ({ adminToken }) => {
  const [step, setStep] = useState(1);
  const [meals, setMeals] = useState([]);
  const [details, setDetails] = useState({});
  const [imagePrompts, setImagePrompts] = useState({});
  const [imageOptions, setImageOptions] = useState({});
  const [selectedImages, setSelectedImages] = useState({});
  const [selectedForInsert, setSelectedForInsert] = useState({});

  // Processing states
  const [uploading, setUploading] = useState(false);
  const [processingId, setProcessingId] = useState(null);
  const [processingAll, setProcessingAll] = useState(false);
  const [progress, setProgress] = useState({ done: 0, total: 0, label: "" });
  const [inserting, setInserting] = useState(false);

  // UI states
  const [expandedId, setExpandedId] = useState(null);
  const [editingId, setEditingId] = useState(null);
  const [editingPromptId, setEditingPromptId] = useState(null);
  const [feedbackId, setFeedbackId] = useState(null);
  const [feedbackText, setFeedbackText] = useState("");

  // Restore state from localStorage
  useEffect(() => {
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      if (saved) {
        const parsed = JSON.parse(saved);
        if (parsed.meals?.length > 0) {
          setMeals(parsed.meals || []);
          setDetails(parsed.details || {});
          setImagePrompts(parsed.imagePrompts || {});
          setImageOptions(parsed.imageOptions || {});
          setSelectedImages(parsed.selectedImages || {});
          setSelectedForInsert(parsed.selectedForInsert || {});
          setStep(parsed.step || 1);
          toast.info("Resumed previous upload session");
        }
      }
    } catch (e) { /* ignore */ }
  }, []);

  // Save state to localStorage
  const saveState = useCallback(() => {
    try {
      const state = { meals, details, imagePrompts, imageOptions, selectedImages, selectedForInsert, step };
      // Don't save base64 images to localStorage (too large)
      const cleanOptions = {};
      Object.keys(imageOptions).forEach(k => {
        cleanOptions[k] = (imageOptions[k] || []).map(img => ({
          url: img.url, filename: img.filename, quality: img.quality
        }));
      });
      localStorage.setItem(STORAGE_KEY, JSON.stringify({ ...state, imageOptions: cleanOptions }));
    } catch (e) { /* ignore quota errors */ }
  }, [meals, details, imagePrompts, imageOptions, selectedImages, selectedForInsert, step]);

  useEffect(() => { if (meals.length > 0) saveState(); }, [meals, details, imagePrompts, selectedImages, selectedForInsert, step, saveState]);

  const clearAll = () => {
    setMeals([]); setDetails({}); setImagePrompts({}); setImageOptions({});
    setSelectedImages({}); setSelectedForInsert({}); setStep(1);
    setExpandedId(null); setEditingId(null);
    localStorage.removeItem(STORAGE_KEY);
    toast.success("Cleared all data");
  };

  const deleteMeal = (mealId) => {
    setMeals(prev => prev.filter(m => m.meal_id !== mealId));
    setDetails(prev => { const n = { ...prev }; delete n[mealId]; return n; });
    setImagePrompts(prev => { const n = { ...prev }; delete n[mealId]; return n; });
    setImageOptions(prev => { const n = { ...prev }; delete n[mealId]; return n; });
    setSelectedImages(prev => { const n = { ...prev }; delete n[mealId]; return n; });
    setSelectedForInsert(prev => { const n = { ...prev }; delete n[mealId]; return n; });
    if (expandedId === mealId) setExpandedId(null);
  };

  const updateField = (mealId, field, value) => {
    setDetails(prev => ({ ...prev, [mealId]: { ...prev[mealId], [field]: value } }));
  };

  // ── STEP 1: Upload ──
  const handleUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append("file", file);
      const res = await axios.post(`${API}/api/admin/bulk-upload?token=${adminToken}`, fd);
      if (res.data.success) {
        setMeals(res.data.meals);
        setDetails({}); setImagePrompts({}); setImageOptions({}); setSelectedImages({}); setSelectedForInsert({});
        toast.success(`Parsed ${res.data.count} meals`);
        setStep(1);
      }
    } catch (err) { toast.error("Failed to parse file"); }
    setUploading(false);
    e.target.value = "";
  };

  // ── STEP 2: Generate Details ──
  const generateDetails = async (meal) => {
    const id = meal.meal_id;
    setProcessingId(id);
    try {
      const res = await axios.post(`${API}/api/admin/bulk-generate-details?token=${adminToken}`, meal);
      if (res.data.success) {
        setDetails(prev => ({ ...prev, [id]: res.data.meal }));
        toast.success(`Details generated for ${meal.meal_name}`);
      }
    } catch (err) { toast.error(`Failed for ${meal.meal_name}`); }
    setProcessingId(null);
  };

  const generateAllDetails = async () => {
    const pending = meals.filter(m => !details[m.meal_id] && !m.is_duplicate);
    if (pending.length === 0) { toast.info("All details already generated"); return; }
    setProcessingAll(true);
    setProgress({ done: 0, total: pending.length, label: "Generating details" });
    for (let i = 0; i < pending.length; i++) {
      try {
        const res = await axios.post(`${API}/api/admin/bulk-generate-details?token=${adminToken}`, pending[i]);
        if (res.data.success) setDetails(prev => ({ ...prev, [pending[i].meal_id]: res.data.meal }));
      } catch (err) { console.error(`Failed for ${pending[i].meal_name}`); }
      setProgress({ done: i + 1, total: pending.length, label: "Generating details" });
    }
    setProcessingAll(false);
    toast.success("All details generated!");
  };

  // ── STEP 3: Generate Images ──
  const generateImagesForMeal = async (meal, feedback = "") => {
    const id = meal.meal_id;
    setProcessingId(id);
    try {
      // Step A: Get image prompt from GPT if we don't have one
      let prompt = imagePrompts[id];
      if (!prompt) {
        const promptRes = await axios.post(
          `${API}/api/admin/bulk-generate-image-prompt?token=${adminToken}&meal_name=${encodeURIComponent(meal.meal_name)}`
        );
        if (promptRes.data.success) {
          prompt = promptRes.data.prompt;
          setImagePrompts(prev => ({ ...prev, [id]: prompt }));
        }
      }

      // Step B: Generate 2 images with quality check
      const res = await axios.post(
        `${API}/api/admin/bulk-generate-image?token=${adminToken}&meal_id=${id}&meal_name=${encodeURIComponent(meal.meal_name)}&image_prompt=${encodeURIComponent(prompt || "")}&user_feedback=${encodeURIComponent(feedback)}`
      );
      if (res.data.success) {
        setImageOptions(prev => ({ ...prev, [id]: res.data.images }));
        setSelectedImages(prev => { const n = { ...prev }; delete n[id]; return n; });
        if (res.data.retried) toast.info(`Images auto-retried for ${meal.meal_name} (quality check)`);
        else toast.success(`Images generated for ${meal.meal_name}`);
      }
    } catch (err) { toast.error(`Image generation failed for ${meal.meal_name}`); }
    setProcessingId(null);
    setFeedbackId(null);
    setFeedbackText("");
  };

  const generateAllImages = async () => {
    const pending = meals.filter(m => details[m.meal_id] && !imageOptions[m.meal_id]);
    if (pending.length === 0) { toast.info("All images already generated"); return; }
    setProcessingAll(true);
    setProgress({ done: 0, total: pending.length, label: "Generating images" });
    for (let i = 0; i < pending.length; i++) {
      const meal = pending[i];
      try {
        let prompt = imagePrompts[meal.meal_id];
        if (!prompt) {
          const promptRes = await axios.post(
            `${API}/api/admin/bulk-generate-image-prompt?token=${adminToken}&meal_name=${encodeURIComponent(meal.meal_name)}`
          );
          if (promptRes.data.success) {
            prompt = promptRes.data.prompt;
            setImagePrompts(prev => ({ ...prev, [meal.meal_id]: prompt }));
          }
        }
        const res = await axios.post(
          `${API}/api/admin/bulk-generate-image?token=${adminToken}&meal_id=${meal.meal_id}&meal_name=${encodeURIComponent(meal.meal_name)}&image_prompt=${encodeURIComponent(prompt || "")}`
        );
        if (res.data.success) {
          setImageOptions(prev => ({ ...prev, [meal.meal_id]: res.data.images }));
        }
      } catch (err) { console.error(`Image failed for ${meal.meal_name}`); }
      setProgress({ done: i + 1, total: pending.length, label: "Generating images" });
    }
    setProcessingAll(false);
    toast.success("All images generated!");
  };

  const selectImage = async (mealId, imgIdx) => {
    const img = imageOptions[mealId]?.[imgIdx];
    if (!img) return;
    setSelectedImages(prev => ({ ...prev, [mealId]: img }));
    // Save as final image
    try {
      await axios.post(
        `${API}/api/admin/bulk-save-image?token=${adminToken}&meal_id=${mealId}&selected_filename=${encodeURIComponent(img.filename)}`
      );
    } catch (err) { /* non-critical */ }
  };

  // ── STEP 4: Insert ──
  const toggleSelectForInsert = (mealId) => {
    setSelectedForInsert(prev => ({ ...prev, [mealId]: !prev[mealId] }));
  };

  const toggleSelectAll = () => {
    const eligible = meals.filter(m => details[m.meal_id]);
    const allSelected = eligible.every(m => selectedForInsert[m.meal_id]);
    const newState = {};
    eligible.forEach(m => { newState[m.meal_id] = !allSelected; });
    setSelectedForInsert(prev => ({ ...prev, ...newState }));
  };

  const handleInsert = async () => {
    const toInsert = meals
      .filter(m => selectedForInsert[m.meal_id] && details[m.meal_id])
      .map(m => {
        const data = { ...details[m.meal_id] };
        if (selectedImages[m.meal_id]) data.image_url = `/api/images/${m.meal_id}.jpg`;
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
    } catch (err) { toast.error("Failed to insert meals"); }
    setInserting(false);
  };

  // ── Computed values ──
  const activeMeals = meals.filter(m => !m.is_duplicate);
  const detailsCount = activeMeals.filter(m => details[m.meal_id]).length;
  const imagesCount = activeMeals.filter(m => imageOptions[m.meal_id]).length;
  const selectedCount = Object.values(selectedForInsert).filter(Boolean).length;

  // ── Step Bar ──
  const StepBar = () => (
    <div className="flex items-center justify-between mb-6 px-2" data-testid="bulk-step-bar">
      {STEPS.map((s, idx) => {
        const Icon = s.icon;
        const isActive = step === s.id;
        const isDone = step > s.id;
        return (
          <div key={s.id} className="flex items-center flex-1">
            <button
              onClick={() => { if (isDone || isActive) setStep(s.id); }}
              className={`flex items-center gap-2 px-3 py-2 rounded-xl text-xs font-medium transition-all
                ${isActive ? "bg-primary text-white shadow-md" : isDone ? "bg-green-50 text-green-700 border border-green-200" : "bg-muted/30 text-muted-foreground"}`}
              data-testid={`bulk-step-${s.id}`}
            >
              {isDone ? <CheckCircle2 size={14} /> : <Icon size={14} />}
              <span className="hidden sm:inline">{s.label}</span>
              <span className="sm:hidden">{s.id}</span>
            </button>
            {idx < STEPS.length - 1 && (
              <div className={`flex-1 h-0.5 mx-2 rounded ${isDone ? "bg-green-300" : "bg-border"}`} />
            )}
          </div>
        );
      })}
    </div>
  );

  // ── Progress Bar ──
  const ProgressBar = () => {
    if (!processingAll) return null;
    const pct = progress.total > 0 ? Math.round((progress.done / progress.total) * 100) : 0;
    return (
      <div className="mb-4 bg-white rounded-xl border border-border/40 p-4 shadow-sm" data-testid="bulk-progress-bar">
        <div className="flex items-center justify-between mb-2">
          <span className="text-sm font-medium text-foreground">{progress.label}...</span>
          <span className="text-xs text-muted-foreground">{progress.done}/{progress.total}</span>
        </div>
        <div className="w-full h-2 bg-muted/30 rounded-full overflow-hidden">
          <div className="h-full bg-primary rounded-full transition-all duration-500" style={{ width: `${pct}%` }} />
        </div>
      </div>
    );
  };

  // ── Meal Card for Details (Step 2) ──
  const DetailCard = ({ meal }) => {
    const id = meal.meal_id;
    const d = details[id];
    const isExpanded = expandedId === id;
    const isEditing = editingId === id;
    const isProcessing = processingId === id;

    return (
      <div className="bg-white rounded-xl border border-border/40 shadow-sm overflow-hidden" data-testid={`detail-card-${id}`}>
        <div className="flex items-center gap-3 px-4 py-3 cursor-pointer hover:bg-muted/10 transition-colors" onClick={() => setExpandedId(isExpanded ? null : id)}>
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2">
              <p className="font-medium text-sm truncate">{meal.meal_name}</p>
              {meal.is_duplicate && <span className="text-[10px] bg-amber-100 text-amber-700 px-1.5 py-0.5 rounded-full font-medium flex-shrink-0">Duplicate</span>}
              {d?.ai_verified && <span className="text-[10px] bg-green-100 text-green-700 px-1.5 py-0.5 rounded-full font-medium flex-shrink-0 flex items-center gap-0.5"><CheckCircle2 size={8} />Verified</span>}
            </div>
            <p className="text-xs text-muted-foreground truncate mt-0.5">{meal.components || meal.meal_name}</p>
          </div>
          <div className="flex items-center gap-2 flex-shrink-0">
            {d ? <Check size={16} className="text-green-600" /> : isProcessing ? <Loader2 size={16} className="animate-spin text-primary" /> : null}
            {isExpanded ? <ChevronUp size={16} className="text-muted-foreground" /> : <ChevronDown size={16} className="text-muted-foreground" />}
          </div>
        </div>

        {isExpanded && (
          <div className="border-t border-border/20 px-4 py-4 space-y-4">
            {/* Actions */}
            <div className="flex gap-2 flex-wrap">
              {!d && (
                <Button size="sm" variant="outline" onClick={() => generateDetails(meal)} disabled={isProcessing} className="gap-1.5 text-xs" data-testid={`gen-details-${id}`}>
                  {isProcessing ? <><Loader2 size={12} className="animate-spin" />Generating...</> : <><Sparkles size={12} />Generate Details</>}
                </Button>
              )}
              {d && (
                <>
                  <Button size="sm" variant="outline" onClick={() => setEditingId(isEditing ? null : id)} className="gap-1.5 text-xs" data-testid={`edit-details-${id}`}>
                    <Edit3 size={12} />{isEditing ? "Done" : "Edit"}
                  </Button>
                  <Button size="sm" variant="outline" onClick={() => generateDetails(meal)} disabled={isProcessing} className="gap-1.5 text-xs" data-testid={`regen-details-${id}`}>
                    <RefreshCw size={12} />Regenerate
                  </Button>
                </>
              )}
              <Button size="sm" variant="outline" onClick={() => deleteMeal(id)} className="gap-1.5 text-xs text-red-600 hover:text-red-700 hover:bg-red-50" data-testid={`delete-meal-${id}`}>
                <Trash2 size={12} />Delete
              </Button>
            </div>

            {/* Detail fields */}
            {d && (
              <div className="space-y-3">
                <div className="grid grid-cols-3 sm:grid-cols-6 gap-2">
                  {[
                    { label: "Type", field: "primary_meal_type" },
                    { label: "Base", field: "base" },
                    { label: "Cuisine", field: "cuisine" },
                    { label: "Calories", field: "calories", suffix: " kcal" },
                    { label: "Protein", field: "protein", suffix: "g" },
                    { label: "Prep", field: "prep_time_min", suffix: " min" },
                  ].map(({ label, field, suffix }) => (
                    <div key={field} className="bg-muted/20 rounded-lg p-2">
                      <p className="text-[10px] text-muted-foreground">{label}</p>
                      {isEditing ? (
                        <input className="w-full text-xs font-medium bg-white border border-border rounded px-1.5 py-0.5 mt-0.5"
                          value={d[field] ?? ""} onChange={(e) => updateField(id, field, ["calories", "protein", "prep_time_min"].includes(field) ? parseInt(e.target.value) || 0 : e.target.value)} />
                      ) : (
                        <p className="text-xs font-medium">{d[field]}{suffix || ""}</p>
                      )}
                    </div>
                  ))}
                </div>

                <div>
                  <p className="text-xs font-medium text-muted-foreground mb-1">Ingredients</p>
                  {isEditing ? (
                    <textarea className="w-full text-xs bg-white border border-border rounded-lg px-3 py-2 resize-none" rows={4}
                      value={(d.ingredients || []).join("\n")}
                      onChange={(e) => updateField(id, "ingredients", e.target.value.split("\n").filter(l => l.trim()))} />
                  ) : (
                    <div className="flex flex-wrap gap-1">{(d.ingredients || []).map((ing, i) => (
                      <span key={i} className="text-[11px] bg-muted/30 px-2 py-0.5 rounded-full">{ing}</span>
                    ))}</div>
                  )}
                </div>

                <div>
                  <p className="text-xs font-medium text-muted-foreground mb-1">Steps</p>
                  {isEditing ? (
                    <textarea className="w-full text-xs bg-white border border-border rounded-lg px-3 py-2 resize-none" rows={4}
                      value={(d.steps || []).join("\n")}
                      onChange={(e) => updateField(id, "steps", e.target.value.split("\n").filter(l => l.trim()))} />
                  ) : (
                    <ol className="text-xs text-muted-foreground space-y-1 list-decimal list-inside">
                      {(d.steps || []).map((s, i) => <li key={i}>{s}</li>)}
                    </ol>
                  )}
                </div>

                {d.notes && (
                  <p className="text-xs text-muted-foreground italic border-l-2 border-primary/30 pl-3">{d.notes}</p>
                )}
              </div>
            )}
          </div>
        )}
      </div>
    );
  };

  // ── Image Card (Step 3) ──
  const ImageCard = ({ meal }) => {
    const id = meal.meal_id;
    const imgs = imageOptions[id];
    const selected = selectedImages[id];
    const prompt = imagePrompts[id];
    const isProcessing = processingId === id;
    const isEditingPrompt = editingPromptId === id;
    const isFeedback = feedbackId === id;

    return (
      <div className="bg-white rounded-xl border border-border/40 shadow-sm overflow-hidden" data-testid={`image-card-${id}`}>
        <div className="px-4 py-3">
          <div className="flex items-center justify-between">
            <div className="flex-1 min-w-0">
              <p className="font-medium text-sm truncate">{meal.meal_name}</p>
              {selected && <p className="text-[10px] text-green-600 font-medium mt-0.5 flex items-center gap-1"><CheckCircle2 size={10} />Image selected</p>}
            </div>
            <div className="flex gap-1.5 flex-shrink-0">
              <Button size="sm" variant="outline" onClick={() => deleteMeal(id)} className="text-xs text-red-600 hover:bg-red-50 h-7 px-2" data-testid={`img-delete-${id}`}>
                <Trash2 size={12} />
              </Button>
            </div>
          </div>

          {/* Image Prompt */}
          {prompt && (
            <div className="mt-2">
              <div className="flex items-center gap-2 mb-1">
                <p className="text-[10px] text-muted-foreground font-medium">AI Prompt</p>
                <button onClick={() => setEditingPromptId(isEditingPrompt ? null : id)} className="text-[10px] text-primary hover:underline" data-testid={`edit-prompt-${id}`}>
                  {isEditingPrompt ? "Done" : "Edit"}
                </button>
              </div>
              {isEditingPrompt ? (
                <textarea className="w-full text-[11px] bg-muted/10 border border-border rounded-lg px-3 py-2 resize-none" rows={3}
                  value={prompt} onChange={(e) => setImagePrompts(prev => ({ ...prev, [id]: e.target.value }))} />
              ) : (
                <p className="text-[11px] text-muted-foreground bg-muted/10 rounded-lg px-3 py-2 line-clamp-2">{prompt}</p>
              )}
            </div>
          )}
        </div>

        {/* Image generation / selection area */}
        <div className="px-4 pb-4">
          {!imgs && !isProcessing && (
            <Button size="sm" variant="outline" onClick={() => generateImagesForMeal(meal)} className="gap-1.5 text-xs w-full" data-testid={`gen-images-${id}`}>
              <Image size={12} />Generate Images
            </Button>
          )}

          {isProcessing && (
            <div className="flex items-center justify-center py-8 gap-2 text-sm text-muted-foreground">
              <Loader2 size={18} className="animate-spin text-primary" />
              <span>Generating & checking quality...</span>
            </div>
          )}

          {imgs && !isProcessing && (
            <div className="space-y-3">
              {/* Two images side by side */}
              <div className="grid grid-cols-2 gap-3">
                {imgs.map((img, idx) => {
                  const isSelected = selected?.filename === img.filename;
                  const quality = img.quality;
                  const score = quality?.overall || 0;
                  return (
                    <div key={idx}
                      onClick={() => selectImage(id, idx)}
                      className={`relative rounded-xl overflow-hidden cursor-pointer border-2 transition-all
                        ${isSelected ? "border-green-500 ring-2 ring-green-200" : "border-border/40 hover:border-primary/50"}`}
                      data-testid={`img-option-${id}-${idx}`}
                    >
                      <img src={img.base64 ? `data:image/jpeg;base64,${img.base64}` : `${API}${img.url}`} alt={`Option ${idx + 1}`} className="w-full aspect-square object-cover" />
                      {isSelected && (
                        <div className="absolute top-2 right-2 w-6 h-6 bg-green-500 rounded-full flex items-center justify-center shadow-md">
                          <Check size={14} className="text-white" />
                        </div>
                      )}
                      {score > 0 && (
                        <div className={`absolute bottom-2 left-2 text-[10px] font-bold px-1.5 py-0.5 rounded-full shadow
                          ${score >= 8 ? "bg-green-100 text-green-700" : score >= 6 ? "bg-amber-100 text-amber-700" : "bg-red-100 text-red-700"}`}>
                          {score}/10
                        </div>
                      )}
                      {quality?.issues && (
                        <div className="absolute bottom-2 right-2">
                          <AlertTriangle size={12} className="text-amber-500" />
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>

              {/* Mini app card preview */}
              {selected && (
                <div className="bg-muted/10 rounded-xl p-3">
                  <p className="text-[10px] text-muted-foreground mb-2 font-medium flex items-center gap-1"><Eye size={10} />App card preview</p>
                  <div className="w-48 mx-auto bg-white rounded-2xl shadow-sm border border-border/40 overflow-hidden">
                    <img src={selected.base64 ? `data:image/jpeg;base64,${selected.base64}` : `${API}${selected.url}`} alt="Preview" className="w-full h-28 object-cover" />
                    <div className="p-2.5">
                      <p className="text-xs font-semibold truncate">{meal.meal_name}</p>
                      <div className="flex gap-2 mt-1 text-[10px] text-muted-foreground">
                        <span>{details[id]?.calories} kcal</span>
                        <span>{details[id]?.protein}g</span>
                        <span>{details[id]?.prep_time_min} min</span>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* Regenerate with feedback */}
              <div className="flex gap-2">
                <Button size="sm" variant="outline" onClick={() => generateImagesForMeal(meal)} className="gap-1.5 text-xs flex-1" data-testid={`regen-images-${id}`}>
                  <RefreshCw size={12} />Regenerate
                </Button>
                <Button size="sm" variant="outline" onClick={() => setFeedbackId(isFeedback ? null : id)} className="gap-1.5 text-xs" data-testid={`feedback-btn-${id}`}>
                  <Edit3 size={12} />Feedback
                </Button>
              </div>

              {isFeedback && (
                <div className="flex gap-2">
                  <input type="text" placeholder="e.g., bhindi looks too raw, make roti folded..."
                    value={feedbackText} onChange={(e) => setFeedbackText(e.target.value)}
                    className="flex-1 text-xs px-3 py-2 border border-border rounded-lg bg-background"
                    data-testid={`feedback-input-${id}`} />
                  <Button size="sm" onClick={() => generateImagesForMeal(meal, feedbackText)} disabled={!feedbackText.trim()} className="text-xs gap-1" data-testid={`feedback-submit-${id}`}>
                    <ArrowRight size={12} />Go
                  </Button>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    );
  };

  // ── Review Card (Step 4) ──
  const ReviewCard = ({ meal }) => {
    const id = meal.meal_id;
    const d = details[id];
    const img = selectedImages[id];
    const isChecked = selectedForInsert[id];
    const hasImage = !!img;

    if (!d) return null;

    return (
      <div className={`bg-white rounded-xl border shadow-sm overflow-hidden transition-all
        ${isChecked ? "border-green-300 ring-1 ring-green-100" : "border-border/40"}`}
        data-testid={`review-card-${id}`}
      >
        <div className="flex items-center gap-3 p-3">
          {/* Checkbox */}
          <button onClick={() => toggleSelectForInsert(id)} className="flex-shrink-0" data-testid={`review-check-${id}`}>
            {isChecked ? <CheckSquare size={20} className="text-green-600" /> : <Square size={20} className="text-muted-foreground/40" />}
          </button>

          {/* Image thumbnail */}
          <div className="w-14 h-14 rounded-lg bg-muted/30 flex-shrink-0 overflow-hidden">
            {img ? (
              <img src={img.base64 ? `data:image/jpeg;base64,${img.base64}` : `${API}${img.url}`} alt={meal.meal_name} className="w-full h-full object-cover" />
            ) : (
              <div className="w-full h-full flex items-center justify-center">
                <AlertTriangle size={16} className="text-amber-400" />
              </div>
            )}
          </div>

          {/* Info */}
          <div className="flex-1 min-w-0">
            <p className="font-medium text-sm truncate">{d.meal_name}</p>
            <div className="flex gap-2 mt-0.5 text-[10px] text-muted-foreground">
              <span>{d.primary_meal_type}</span>
              <span>{d.calories} kcal</span>
              <span>{d.protein}g protein</span>
            </div>
            {!hasImage && <p className="text-[10px] text-amber-600 font-medium mt-0.5 flex items-center gap-1"><AlertTriangle size={9} />No image selected</p>}
          </div>

          {/* Delete */}
          <Button size="sm" variant="ghost" onClick={() => deleteMeal(id)} className="text-red-500 hover:bg-red-50 h-8 w-8 p-0" data-testid={`review-delete-${id}`}>
            <Trash2 size={14} />
          </Button>
        </div>
      </div>
    );
  };

  // ──────── RENDER ────────

  return (
    <div className="space-y-4" data-testid="bulk-upload-panel">
      <StepBar />
      <ProgressBar />

      {/* ── STEP 1: Upload ── */}
      {step === 1 && (
        <div className="space-y-4">
          {meals.length === 0 ? (
            <div className="bg-white rounded-2xl shadow-lg p-10 border border-border/40 text-center" data-testid="bulk-upload-area">
              <div className="w-16 h-16 rounded-full bg-primary/10 flex items-center justify-center mx-auto mb-4">
                <Upload size={28} className="text-primary" />
              </div>
              <h2 className="text-lg font-semibold mb-1">Upload Meals</h2>
              <p className="text-muted-foreground text-sm mb-6">Upload an Excel file with meal_id, meal_name, and components columns</p>
              <label className="inline-flex items-center gap-2 px-6 py-3 bg-primary text-white rounded-xl cursor-pointer hover:bg-primary/90 transition-colors font-medium text-sm">
                <Upload size={16} />{uploading ? "Uploading..." : "Choose Excel File"}
                <input type="file" accept=".xlsx,.xls,.csv" onChange={handleUpload} className="hidden" disabled={uploading} data-testid="bulk-file-input" />
              </label>
            </div>
          ) : (
            <>
              <div className="bg-white rounded-xl border border-border/40 p-4 shadow-sm">
                <div className="flex items-center justify-between">
                  <div>
                    <h2 className="text-base font-semibold">{meals.length} Meals Parsed</h2>
                    <p className="text-xs text-muted-foreground mt-0.5">
                      {meals.filter(m => m.is_duplicate).length > 0 && (
                        <span className="text-amber-600">{meals.filter(m => m.is_duplicate).length} duplicates found</span>
                      )}
                    </p>
                  </div>
                  <div className="flex gap-2">
                    <label className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium border border-border rounded-lg cursor-pointer hover:bg-muted/50 transition-colors">
                      <Upload size={12} />Re-upload
                      <input type="file" accept=".xlsx,.xls,.csv" onChange={handleUpload} className="hidden" data-testid="bulk-reupload-input" />
                    </label>
                    <Button size="sm" onClick={() => setStep(2)} className="gap-1.5 text-xs" data-testid="step1-next-btn">
                      Next <ArrowRight size={12} />
                    </Button>
                  </div>
                </div>
              </div>

              <div className="space-y-2">
                {meals.map(meal => (
                  <div key={meal.meal_id} className="bg-white rounded-lg border border-border/40 px-4 py-3 flex items-center gap-3" data-testid={`parsed-meal-${meal.meal_id}`}>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2">
                        <p className="text-sm font-medium truncate">{meal.meal_name}</p>
                        {meal.is_duplicate && <span className="text-[10px] bg-amber-100 text-amber-700 px-1.5 py-0.5 rounded-full font-medium flex-shrink-0">Already in DB</span>}
                      </div>
                      <p className="text-xs text-muted-foreground truncate">{meal.components || "—"}</p>
                    </div>
                    <Button size="sm" variant="ghost" onClick={() => deleteMeal(meal.meal_id)} className="text-red-500 hover:bg-red-50 h-8 w-8 p-0" data-testid={`step1-delete-${meal.meal_id}`}>
                      <Trash2 size={14} />
                    </Button>
                  </div>
                ))}
              </div>
            </>
          )}
        </div>
      )}

      {/* ── STEP 2: Details ── */}
      {step === 2 && (
        <div className="space-y-4">
          <div className="bg-white rounded-xl border border-border/40 p-4 shadow-sm">
            <div className="flex items-center justify-between flex-wrap gap-3">
              <div>
                <h2 className="text-base font-semibold">Generate Meal Details</h2>
                <p className="text-xs text-muted-foreground mt-0.5">
                  {detailsCount}/{activeMeals.length} generated · AI verified with self-review
                </p>
              </div>
              <div className="flex gap-2 flex-wrap">
                <Button size="sm" variant="outline" onClick={() => setStep(1)} className="gap-1.5 text-xs">
                  <ArrowLeft size={12} />Back
                </Button>
                {detailsCount < activeMeals.length && (
                  <Button size="sm" variant="outline" onClick={generateAllDetails} disabled={processingAll} className="gap-1.5 text-xs" data-testid="gen-all-details-btn">
                    {processingAll ? <><Loader2 size={12} className="animate-spin" />{progress.done}/{progress.total}</> : <><Sparkles size={12} />Generate All</>}
                  </Button>
                )}
                {detailsCount > 0 && (
                  <Button size="sm" onClick={() => setStep(3)} className="gap-1.5 text-xs" data-testid="step2-next-btn">
                    Next: Images <ArrowRight size={12} />
                  </Button>
                )}
              </div>
            </div>
          </div>

          <div className="space-y-2">
            {meals.filter(m => !m.is_duplicate).map(meal => <DetailCard key={meal.meal_id} meal={meal} />)}
            {meals.filter(m => m.is_duplicate).length > 0 && (
              <div className="border-t border-border/30 pt-3 mt-3">
                <p className="text-xs text-muted-foreground mb-2 font-medium">Duplicates (already in DB)</p>
                {meals.filter(m => m.is_duplicate).map(meal => <DetailCard key={meal.meal_id} meal={meal} />)}
              </div>
            )}
          </div>
        </div>
      )}

      {/* ── STEP 3: Images ── */}
      {step === 3 && (
        <div className="space-y-4">
          <div className="bg-white rounded-xl border border-border/40 p-4 shadow-sm">
            <div className="flex items-center justify-between flex-wrap gap-3">
              <div>
                <h2 className="text-base font-semibold">Generate Images</h2>
                <p className="text-xs text-muted-foreground mt-0.5">
                  {imagesCount}/{detailsCount} generated · 2 options per meal · AI quality checked
                </p>
              </div>
              <div className="flex gap-2 flex-wrap">
                <Button size="sm" variant="outline" onClick={() => setStep(2)} className="gap-1.5 text-xs">
                  <ArrowLeft size={12} />Back
                </Button>
                {imagesCount < detailsCount && (
                  <Button size="sm" variant="outline" onClick={generateAllImages} disabled={processingAll} className="gap-1.5 text-xs" data-testid="gen-all-images-btn">
                    {processingAll ? <><Loader2 size={12} className="animate-spin" />{progress.done}/{progress.total}</> : <><Image size={12} />Generate All</>}
                  </Button>
                )}
                {imagesCount > 0 && (
                  <Button size="sm" onClick={() => { setStep(4); meals.filter(m => details[m.meal_id]).forEach(m => { if (!selectedForInsert.hasOwnProperty(m.meal_id)) setSelectedForInsert(prev => ({ ...prev, [m.meal_id]: true })); }); }} className="gap-1.5 text-xs" data-testid="step3-next-btn">
                    Review & Save <ArrowRight size={12} />
                  </Button>
                )}
              </div>
            </div>
          </div>

          <div className="space-y-3">
            {meals.filter(m => details[m.meal_id]).map(meal => <ImageCard key={meal.meal_id} meal={meal} />)}
          </div>
        </div>
      )}

      {/* ── STEP 4: Review & Save ── */}
      {step === 4 && (
        <div className="space-y-4">
          <div className="bg-white rounded-xl border border-border/40 p-4 shadow-sm">
            <div className="flex items-center justify-between flex-wrap gap-3">
              <div>
                <h2 className="text-base font-semibold">Review & Save</h2>
                <p className="text-xs text-muted-foreground mt-0.5">
                  {selectedCount} of {meals.filter(m => details[m.meal_id]).length} meals selected
                </p>
              </div>
              <div className="flex gap-2 flex-wrap">
                <Button size="sm" variant="outline" onClick={() => setStep(3)} className="gap-1.5 text-xs">
                  <ArrowLeft size={12} />Back
                </Button>
                <Button size="sm" variant="outline" onClick={toggleSelectAll} className="gap-1.5 text-xs" data-testid="toggle-select-all-btn">
                  {meals.filter(m => details[m.meal_id]).every(m => selectedForInsert[m.meal_id]) ? <><Square size={12} />Deselect All</> : <><CheckSquare size={12} />Select All</>}
                </Button>
                <Button size="sm" onClick={handleInsert} disabled={inserting || selectedCount === 0} className="gap-1.5 text-xs" data-testid="insert-selected-btn">
                  {inserting ? <><Loader2 size={12} className="animate-spin" />Saving...</> : <><Save size={12} />Add {selectedCount} Meals to DB</>}
                </Button>
              </div>
            </div>
          </div>

          <div className="space-y-2">
            {meals.filter(m => details[m.meal_id]).map(meal => <ReviewCard key={meal.meal_id} meal={meal} />)}
          </div>

          {meals.filter(m => details[m.meal_id] && !selectedImages[m.meal_id]).length > 0 && (
            <div className="bg-amber-50 border border-amber-200 rounded-xl p-3 flex items-start gap-2" data-testid="no-image-warning">
              <AlertTriangle size={16} className="text-amber-500 flex-shrink-0 mt-0.5" />
              <p className="text-xs text-amber-700">
                {meals.filter(m => details[m.meal_id] && !selectedImages[m.meal_id]).length} meal(s) have no image selected. They will be added with a placeholder.
              </p>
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

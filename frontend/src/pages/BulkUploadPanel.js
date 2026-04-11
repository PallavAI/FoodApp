import { useState } from "react";
import axios from "axios";
import { toast } from "sonner";
import { Upload, RefreshCw, Check, X, Edit3, Image, Loader2, ChevronDown, ChevronUp, Plus } from "lucide-react";
import { Button } from "../components/ui/button";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

const BulkUploadPanel = ({ adminToken }) => {
  const [uploadedMeals, setUploadedMeals] = useState([]);
  const [generatedMeals, setGeneratedMeals] = useState({});
  const [generatedImages, setGeneratedImages] = useState({});
  const [generatingId, setGeneratingId] = useState(null);
  const [generatingImageId, setGeneratingImageId] = useState(null);
  const [editingId, setEditingId] = useState(null);
  const [expandedId, setExpandedId] = useState(null);
  const [imagePrompts, setImagePrompts] = useState({});
  const [inserting, setInserting] = useState(false);
  const [generatingAll, setGeneratingAll] = useState(false);
  const [progress, setProgress] = useState({ done: 0, total: 0 });

  const handleFileUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;

    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await axios.post(`${BACKEND_URL}/api/admin/bulk-upload?token=${adminToken}`, formData);
      if (res.data.success) {
        setUploadedMeals(res.data.meals);
        setGeneratedMeals({});
        setGeneratedImages({});
        toast.success(`Parsed ${res.data.count} meals from file`);
      }
    } catch (err) {
      toast.error("Failed to parse file");
    }
  };

  const generateDetails = async (meal) => {
    const id = meal.meal_id;
    setGeneratingId(id);
    try {
      const res = await axios.post(`${BACKEND_URL}/api/admin/bulk-generate-details?token=${adminToken}`, meal);
      if (res.data.success) {
        setGeneratedMeals(prev => ({ ...prev, [id]: res.data.meal }));
        toast.success(`Generated details for ${meal.meal_name}`);
      }
    } catch (err) {
      toast.error(`Failed to generate details for ${meal.meal_name}`);
    }
    setGeneratingId(null);
  };

  const generateImage = async (mealId, mealName) => {
    setGeneratingImageId(mealId);
    try {
      const customPrompt = imagePrompts[mealId] || "";
      const res = await axios.post(
        `${BACKEND_URL}/api/admin/bulk-generate-image?token=${adminToken}&meal_id=${mealId}&meal_name=${encodeURIComponent(mealName)}&custom_prompt=${encodeURIComponent(customPrompt)}`
      );
      if (res.data.success) {
        setGeneratedImages(prev => ({
          ...prev,
          [mealId]: { url: res.data.image_url, base64: res.data.image_base64, approved: false }
        }));
        toast.success(`Image generated for ${mealName}`);
      }
    } catch (err) {
      toast.error(`Failed to generate image for ${mealName}`);
    }
    setGeneratingImageId(null);
  };

  const generateAllDetails = async () => {
    setGeneratingAll(true);
    const toGenerate = uploadedMeals.filter(m => !generatedMeals[m.meal_id]);
    setProgress({ done: 0, total: toGenerate.length });

    for (let i = 0; i < toGenerate.length; i++) {
      const meal = toGenerate[i];
      try {
        const res = await axios.post(`${BACKEND_URL}/api/admin/bulk-generate-details?token=${adminToken}`, meal);
        if (res.data.success) {
          setGeneratedMeals(prev => ({ ...prev, [meal.meal_id]: res.data.meal }));
        }
      } catch (err) {
        console.error(`Failed for ${meal.meal_name}`);
      }
      setProgress({ done: i + 1, total: toGenerate.length });
    }
    setGeneratingAll(false);
    toast.success("All meal details generated!");
  };

  const generateAllImages = async () => {
    const mealsWithDetails = uploadedMeals.filter(m => generatedMeals[m.meal_id] && !generatedImages[m.meal_id]);
    setProgress({ done: 0, total: mealsWithDetails.length });

    for (let i = 0; i < mealsWithDetails.length; i++) {
      const meal = mealsWithDetails[i];
      setGeneratingImageId(meal.meal_id);
      try {
        const res = await axios.post(
          `${BACKEND_URL}/api/admin/bulk-generate-image?token=${adminToken}&meal_id=${meal.meal_id}&meal_name=${encodeURIComponent(meal.meal_name)}`
        );
        if (res.data.success) {
          setGeneratedImages(prev => ({
            ...prev,
            [meal.meal_id]: { url: res.data.image_url, base64: res.data.image_base64, approved: false }
          }));
        }
      } catch (err) {
        console.error(`Image failed for ${meal.meal_name}`);
      }
      setProgress({ done: i + 1, total: mealsWithDetails.length });
    }
    setGeneratingImageId(null);
    toast.success("All images generated!");
  };

  const updateField = (mealId, field, value) => {
    setGeneratedMeals(prev => ({
      ...prev,
      [mealId]: { ...prev[mealId], [field]: value }
    }));
  };

  const handleBulkInsert = async () => {
    const mealsToInsert = uploadedMeals
      .filter(m => generatedMeals[m.meal_id])
      .map(m => {
        const data = { ...generatedMeals[m.meal_id] };
        if (generatedImages[m.meal_id]) {
          data.image_url = generatedImages[m.meal_id].url;
        }
        return data;
      });

    if (mealsToInsert.length === 0) {
      toast.error("No meals ready to insert");
      return;
    }

    setInserting(true);
    try {
      const res = await axios.post(`${BACKEND_URL}/api/admin/bulk-insert?token=${adminToken}`, mealsToInsert);
      if (res.data.success) {
        toast.success(res.data.message);
        setUploadedMeals([]);
        setGeneratedMeals({});
        setGeneratedImages({});
      }
    } catch (err) {
      toast.error("Failed to insert meals");
    }
    setInserting(false);
  };

  const readyCount = uploadedMeals.filter(m => generatedMeals[m.meal_id]).length;
  const imageCount = uploadedMeals.filter(m => generatedImages[m.meal_id]).length;

  return (
    <div className="space-y-6" data-testid="bulk-upload-panel">
      {/* Upload Area */}
      {uploadedMeals.length === 0 ? (
        <div className="bg-white rounded-2xl shadow-lg p-8 border border-border/40 text-center">
          <Upload size={48} className="mx-auto text-muted-foreground mb-4" />
          <h2 className="text-xl font-semibold mb-2">Bulk Upload Meals</h2>
          <p className="text-muted-foreground text-sm mb-6">Upload an Excel file with meal_id, meal_name, and components columns</p>
          <label className="inline-flex items-center gap-2 px-6 py-3 bg-primary text-white rounded-xl cursor-pointer hover:bg-primary/90 transition-colors font-medium">
            <Upload size={18} />Choose Excel File
            <input type="file" accept=".xlsx,.xls,.csv" onChange={handleFileUpload} className="hidden" data-testid="bulk-file-input" />
          </label>
        </div>
      ) : (
        <>
          {/* Summary Bar */}
          <div className="bg-white rounded-2xl shadow-lg p-5 border border-border/40">
            <div className="flex items-center justify-between flex-wrap gap-3">
              <div>
                <h2 className="text-lg font-semibold">{uploadedMeals.length} Meals Uploaded</h2>
                <p className="text-xs text-muted-foreground mt-1">
                  Details: {readyCount}/{uploadedMeals.length} · Images: {imageCount}/{uploadedMeals.length}
                </p>
              </div>
              <div className="flex gap-2 flex-wrap">
                {readyCount < uploadedMeals.length && (
                  <Button onClick={generateAllDetails} disabled={generatingAll} variant="outline" className="gap-2 text-sm" data-testid="generate-all-details-btn">
                    {generatingAll ? <><Loader2 size={14} className="animate-spin" />Generating {progress.done}/{progress.total}</> : <><RefreshCw size={14} />Generate All Details</>}
                  </Button>
                )}
                {readyCount > imageCount && (
                  <Button onClick={generateAllImages} disabled={generatingImageId} variant="outline" className="gap-2 text-sm" data-testid="generate-all-images-btn">
                    {generatingImageId ? <><Loader2 size={14} className="animate-spin" />Images {progress.done}/{progress.total}</> : <><Image size={14} />Generate All Images</>}
                  </Button>
                )}
                {readyCount > 0 && (
                  <Button onClick={handleBulkInsert} disabled={inserting} className="gap-2 text-sm" data-testid="bulk-insert-btn">
                    {inserting ? <><Loader2 size={14} className="animate-spin" />Inserting...</> : <><Plus size={14} />Add {readyCount} Meals to Database</>}
                  </Button>
                )}
              </div>
            </div>
          </div>

          {/* Meal Cards */}
          <div className="space-y-3">
            {uploadedMeals.map((meal) => {
              const id = meal.meal_id;
              const details = generatedMeals[id];
              const image = generatedImages[id];
              const isExpanded = expandedId === id;
              const isEditing = editingId === id;

              return (
                <div key={id} className="bg-white rounded-xl border border-border/40 shadow-sm overflow-hidden" data-testid={`bulk-meal-${id}`}>
                  {/* Header Row */}
                  <div
                    className="flex items-center gap-3 px-4 py-3 cursor-pointer hover:bg-muted/20 transition-colors"
                    onClick={() => setExpandedId(isExpanded ? null : id)}
                  >
                    {/* Image thumbnail */}
                    <div className="w-12 h-12 rounded-lg bg-muted/30 flex-shrink-0 overflow-hidden">
                      {image ? (
                        <img src={`data:image/jpeg;base64,${image.base64}`} alt={meal.meal_name} className="w-full h-full object-cover" />
                      ) : (
                        <div className="w-full h-full flex items-center justify-center"><Image size={16} className="text-muted-foreground/40" /></div>
                      )}
                    </div>

                    <div className="flex-1 min-w-0">
                      <p className="font-medium text-sm truncate">{meal.meal_name}</p>
                      <p className="text-xs text-muted-foreground truncate">{meal.components}</p>
                    </div>

                    {/* Status badges */}
                    <div className="flex items-center gap-1.5 flex-shrink-0">
                      {details ? (
                        <span className="w-5 h-5 rounded-full bg-green-100 flex items-center justify-center"><Check size={12} className="text-green-600" /></span>
                      ) : generatingId === id ? (
                        <Loader2 size={16} className="animate-spin text-primary" />
                      ) : (
                        <span className="w-5 h-5 rounded-full bg-muted/30 flex items-center justify-center text-muted-foreground/40 text-xs">?</span>
                      )}
                      {image ? (
                        <span className="w-5 h-5 rounded-full bg-blue-100 flex items-center justify-center"><Image size={10} className="text-blue-600" /></span>
                      ) : null}
                      {isExpanded ? <ChevronUp size={16} className="text-muted-foreground" /> : <ChevronDown size={16} className="text-muted-foreground" />}
                    </div>
                  </div>

                  {/* Expanded Detail */}
                  {isExpanded && (
                    <div className="border-t border-border/30 px-4 py-4 space-y-4">
                      {/* Action buttons */}
                      <div className="flex gap-2 flex-wrap">
                        {!details && (
                          <Button size="sm" variant="outline" onClick={() => generateDetails(meal)} disabled={generatingId === id} className="gap-1.5 text-xs">
                            {generatingId === id ? <><Loader2 size={12} className="animate-spin" />Generating...</> : <><RefreshCw size={12} />Generate Details</>}
                          </Button>
                        )}
                        {details && (
                          <>
                            <Button size="sm" variant="outline" onClick={() => setEditingId(isEditing ? null : id)} className="gap-1.5 text-xs">
                              <Edit3 size={12} />{isEditing ? "Done Editing" : "Edit"}
                            </Button>
                            <Button size="sm" variant="outline" onClick={() => generateDetails(meal)} disabled={generatingId === id} className="gap-1.5 text-xs">
                              <RefreshCw size={12} />Regenerate
                            </Button>
                          </>
                        )}
                        {details && (
                          <Button size="sm" variant="outline" onClick={() => generateImage(id, meal.meal_name)} disabled={generatingImageId === id} className="gap-1.5 text-xs">
                            {generatingImageId === id ? <><Loader2 size={12} className="animate-spin" />Generating...</> : <><Image size={12} />{image ? "Regenerate Image" : "Generate Image"}</>}
                          </Button>
                        )}
                      </div>

                      {/* Generated details */}
                      {details && (
                        <div className="space-y-3">
                          {/* Quick info row */}
                          <div className="grid grid-cols-3 sm:grid-cols-6 gap-2">
                            {[
                              { label: "Type", field: "primary_meal_type" },
                              { label: "Base", field: "base" },
                              { label: "Cuisine", field: "cuisine" },
                              { label: "Calories", field: "calories" },
                              { label: "Protein", field: "protein" },
                              { label: "Prep", field: "prep_time_min" },
                            ].map(({ label, field }) => (
                              <div key={field} className="bg-muted/20 rounded-lg p-2">
                                <p className="text-[10px] text-muted-foreground">{label}</p>
                                {isEditing ? (
                                  <input
                                    className="w-full text-xs font-medium bg-white border border-border rounded px-1.5 py-0.5 mt-0.5"
                                    value={details[field] || ""}
                                    onChange={(e) => updateField(id, field, field === "calories" || field === "protein" || field === "prep_time_min" ? parseInt(e.target.value) || 0 : e.target.value)}
                                  />
                                ) : (
                                  <p className="text-xs font-medium">{details[field]}{field === "calories" ? " kcal" : field === "protein" ? "g" : field === "prep_time_min" ? " min" : ""}</p>
                                )}
                              </div>
                            ))}
                          </div>

                          {/* Ingredients */}
                          <div>
                            <p className="text-xs font-medium text-muted-foreground mb-1">Ingredients</p>
                            {isEditing ? (
                              <textarea
                                className="w-full text-xs bg-white border border-border rounded-lg px-3 py-2 resize-none"
                                rows={4}
                                value={(details.ingredients || []).join("\n")}
                                onChange={(e) => updateField(id, "ingredients", e.target.value.split("\n").filter(l => l.trim()))}
                              />
                            ) : (
                              <div className="flex flex-wrap gap-1">
                                {(details.ingredients || []).map((ing, i) => (
                                  <span key={i} className="text-xs bg-muted/30 px-2 py-0.5 rounded-full">{ing}</span>
                                ))}
                              </div>
                            )}
                          </div>

                          {/* Steps */}
                          <div>
                            <p className="text-xs font-medium text-muted-foreground mb-1">Steps</p>
                            {isEditing ? (
                              <textarea
                                className="w-full text-xs bg-white border border-border rounded-lg px-3 py-2 resize-none"
                                rows={4}
                                value={(details.steps || []).join("\n")}
                                onChange={(e) => updateField(id, "steps", e.target.value.split("\n").filter(l => l.trim()))}
                              />
                            ) : (
                              <ol className="text-xs text-muted-foreground space-y-1 list-decimal list-inside">
                                {(details.steps || []).map((step, i) => <li key={i}>{step}</li>)}
                              </ol>
                            )}
                          </div>
                        </div>
                      )}

                      {/* Image section */}
                      {image && (
                        <div className="space-y-2">
                          <p className="text-xs font-medium text-muted-foreground">Generated Image</p>
                          <img src={`data:image/jpeg;base64,${image.base64}`} alt={meal.meal_name} className="w-full max-w-xs rounded-xl shadow-sm" />
                          <div className="flex gap-2 items-center">
                            <input
                              type="text"
                              placeholder="Custom image prompt (optional)"
                              value={imagePrompts[id] || ""}
                              onChange={(e) => setImagePrompts(prev => ({ ...prev, [id]: e.target.value }))}
                              className="flex-1 text-xs px-3 py-2 border border-border rounded-lg bg-background"
                            />
                            <Button size="sm" variant="outline" onClick={() => generateImage(id, meal.meal_name)} disabled={generatingImageId === id} className="gap-1 text-xs flex-shrink-0">
                              <RefreshCw size={12} />Redo
                            </Button>
                          </div>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </div>

          {/* Reset */}
          <div className="text-center">
            <button onClick={() => { setUploadedMeals([]); setGeneratedMeals({}); setGeneratedImages({}); }} className="text-xs text-muted-foreground hover:text-foreground transition-colors">
              <X size={12} className="inline mr-1" />Clear all and start over
            </button>
          </div>
        </>
      )}
    </div>
  );
};

export default BulkUploadPanel;

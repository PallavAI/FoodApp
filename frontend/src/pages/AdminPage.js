import { useState, useEffect } from "react";
import axios from "axios";
import { toast } from "sonner";
import { Shield, LogOut, BarChart3, Plus, X, RefreshCw, Upload, Users, ChevronDown, ChevronUp, Settings } from "lucide-react";
import { Button } from "../components/ui/button";
import BulkUploadPanel from "./BulkUploadPanel";
import ManageMealsPanel from "./ManageMealsPanel";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

const AdminPage = () => {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [adminToken, setAdminToken] = useState(() => localStorage.getItem("adminToken") || "");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [checkingToken, setCheckingToken] = useState(true);
  
  const [dishForm, setDishForm] = useState({
    meal_name: "", components: "", primary_meal_type: "Lunch", secondary_meal_type: "",
    cuisine: "Indian", base: "Rice", complexity: "Easy", prep_time_min: 30, jain_safe: true,
    notes: "", calories: 350, protein: 10, diabetic_score: 3, ingredients: "", steps: ""
  });
  const [imageFile, setImageFile] = useState(null);
  const [imagePreview, setImagePreview] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [activeTab, setActiveTab] = useState("analytics");
  const [analytics, setAnalytics] = useState(null);
  const [analyticsLoading, setAnalyticsLoading] = useState(false);
  const [expandedUser, setExpandedUser] = useState(null);
  const [cleaningUp, setCleaningUp] = useState(false);
  const [resettingUsers, setResettingUsers] = useState(false);

  const fetchAnalytics = async (token) => {
    setAnalyticsLoading(true);
    try {
      const response = await axios.get(`${BACKEND_URL}/api/admin/analytics?token=${token}`);
      if (response.data.success) setAnalytics(response.data);
    } catch (error) { console.error("Error fetching analytics:", error); }
    setAnalyticsLoading(false);
  };

  const handleCleanupTestUsers = async () => {
    if (!window.confirm("Remove all test/dummy users (example.com emails, 0 activity)? Real users are safe.")) return;
    setCleaningUp(true);
    try {
      const response = await axios.delete(`${BACKEND_URL}/api/admin/test-users?token=${adminToken}`);
      if (response.data.success) { toast.success(response.data.message); fetchAnalytics(adminToken); }
    } catch (error) { toast.error("Failed to clean up test users"); }
    setCleaningUp(false);
  };

  const handleResetAllUsers = async () => {
    if (!window.confirm("This will erase ALL meal history, actions, and seen meals for every user. They will also need to redo onboarding. Are you sure?")) return;
    if (!window.confirm("FINAL CONFIRMATION: This cannot be undone. Proceed with V2 reset?")) return;
    setResettingUsers(true);
    try {
      const response = await axios.post(`${BACKEND_URL}/api/admin/reset-users?token=${adminToken}`);
      if (response.data.success) {
        toast.success("All user activity reset for V2 launch!");
        fetchAnalytics(adminToken);
      }
    } catch (error) { toast.error("Failed to reset users"); }
    setResettingUsers(false);
  };

  useEffect(() => {
    const verifyToken = async () => {
      if (!adminToken) { setCheckingToken(false); return; }
      try {
        const response = await axios.get(`${BACKEND_URL}/api/admin/verify?token=${adminToken}`);
        if (response.data.success) { setIsAuthenticated(true); fetchAnalytics(adminToken); }
      } catch (error) { localStorage.removeItem("adminToken"); setAdminToken(""); setIsAuthenticated(false); }
      setCheckingToken(false);
    };
    verifyToken();
  }, [adminToken]);

  const handleLogin = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const response = await axios.post(`${BACKEND_URL}/api/admin/login`, { email, password });
      if (response.data.success) {
        setAdminToken(response.data.token);
        localStorage.setItem("adminToken", response.data.token);
        setIsAuthenticated(true);
        fetchAnalytics(response.data.token);
        toast.success("Welcome, Admin!");
      }
    } catch (error) { toast.error(error.response?.data?.detail || "Invalid credentials"); }
    setLoading(false);
  };

  const handleLogout = () => { localStorage.removeItem("adminToken"); setAdminToken(""); setIsAuthenticated(false); toast.success("Logged out"); };

  const handleImageChange = (e) => {
    const file = e.target.files[0];
    if (file) { setImageFile(file); const reader = new FileReader(); reader.onloadend = () => setImagePreview(reader.result); reader.readAsDataURL(file); }
  };

  const handleSubmitDish = async (e) => {
    e.preventDefault();
    if (!imageFile) { toast.error("Please select an image"); return; }
    setSubmitting(true);
    try {
      const formData = new FormData();
      Object.entries(dishForm).forEach(([k, v]) => formData.append(k, v));
      formData.append("token", adminToken);
      formData.append("image", imageFile);
      const response = await axios.post(`${BACKEND_URL}/api/admin/dishes`, formData, { headers: { "Content-Type": "multipart/form-data" } });
      if (response.data.success) {
        toast.success(`Dish "${dishForm.meal_name}" added successfully!`);
        setDishForm({ meal_name: "", components: "", primary_meal_type: "Lunch", secondary_meal_type: "", cuisine: "Indian", base: "Rice", complexity: "Easy", prep_time_min: 30, jain_safe: true, notes: "", calories: 350, protein: 10, diabetic_score: 3, ingredients: "", steps: "" });
        setImageFile(null); setImagePreview(null);
      }
    } catch (error) { toast.error(error.response?.data?.detail || "Failed to add dish"); }
    setSubmitting(false);
  };

  if (checkingToken) return (<div className="min-h-screen flex items-center justify-center"><div className="animate-spin w-8 h-8 border-2 border-primary border-t-transparent rounded-full"></div></div>);

  if (!isAuthenticated) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center px-4">
        <div className="w-full max-w-md">
          <div className="bg-white rounded-2xl shadow-xl p-8 border border-border/40">
            <div className="text-center mb-8">
              <div className="w-16 h-16 rounded-full bg-primary/10 flex items-center justify-center mx-auto mb-4"><Shield size={32} className="text-primary" /></div>
              <h1 className="text-2xl font-bold text-foreground" data-testid="admin-login-title">Admin Panel</h1>
              <p className="text-muted-foreground mt-2">Sign in to manage dishes</p>
            </div>
            <form onSubmit={handleLogin} className="space-y-4" data-testid="admin-login-form">
              <div>
                <label className="block text-sm font-medium mb-2">Email</label>
                <input type="email" value={email} onChange={(e) => setEmail(e.target.value)}
                  className="w-full px-4 py-3 rounded-xl border border-border bg-background focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
                  placeholder="admin@example.com" required data-testid="admin-email-input" />
              </div>
              <div>
                <label className="block text-sm font-medium mb-2">Password</label>
                <input type="password" value={password} onChange={(e) => setPassword(e.target.value)}
                  className="w-full px-4 py-3 rounded-xl border border-border bg-background focus:ring-2 focus:ring-primary focus:border-transparent outline-none"
                  placeholder="••••••••" required data-testid="admin-password-input" />
              </div>
              <Button type="submit" disabled={loading} className="w-full btn-primary py-6 text-lg rounded-xl" data-testid="admin-login-submit">
                {loading ? "Signing in..." : "Sign In"}
              </Button>
            </form>
          </div>
        </div>
      </div>
    );
  }

  const formatLastActive = (isoStr) => {
    if (!isoStr || isoStr === "Never") return "Never";
    try {
      const d = new Date(isoStr); const now = new Date(); const diffDays = Math.floor((now - d) / (1000 * 60 * 60 * 24));
      if (diffDays === 0) return "Today"; if (diffDays === 1) return "Yesterday";
      if (diffDays < 7) return `${diffDays} days ago`; if (diffDays < 30) return `${Math.floor(diffDays / 7)} weeks ago`;
      return `${Math.floor(diffDays / 30)} months ago`;
    } catch { return isoStr; }
  };

  const statusConfig = {
    active: { label: "Active", color: "bg-green-100 text-green-700", dot: "bg-green-500" },
    dormant: { label: "Dormant", color: "bg-yellow-100 text-yellow-700", dot: "bg-yellow-500" },
    inactive: { label: "Inactive", color: "bg-red-100 text-red-700", dot: "bg-red-500" }
  };

  return (
    <div className="min-h-screen bg-background py-8 px-4">
      <div className="max-w-4xl mx-auto">
        <div className="flex items-center justify-between mb-6">
          <div><h1 className="text-2xl font-bold text-foreground">Admin Panel</h1><p className="text-muted-foreground text-sm">Manage dishes & track users</p></div>
          <Button variant="outline" onClick={handleLogout} className="gap-2" data-testid="admin-logout-btn"><LogOut size={18} />Logout</Button>
        </div>

        <div className="flex gap-2 mb-6" data-testid="admin-tabs">
          <button onClick={() => { setActiveTab("analytics"); if (!analytics) fetchAnalytics(adminToken); }}
            className={`flex items-center gap-2 px-4 py-2.5 rounded-xl text-sm font-medium transition-all ${activeTab === "analytics" ? "bg-primary text-white shadow-md" : "bg-white text-muted-foreground border border-border hover:bg-muted/50"}`}
            data-testid="admin-tab-analytics"><BarChart3 size={16} />Analytics</button>
          <button onClick={() => setActiveTab("add-dish")}
            className={`flex items-center gap-2 px-4 py-2.5 rounded-xl text-sm font-medium transition-all ${activeTab === "add-dish" ? "bg-primary text-white shadow-md" : "bg-white text-muted-foreground border border-border hover:bg-muted/50"}`}
            data-testid="admin-tab-add-dish"><Plus size={16} />Add Dish</button>
          <button onClick={() => setActiveTab("bulk-upload")}
            className={`flex items-center gap-2 px-4 py-2.5 rounded-xl text-sm font-medium transition-all ${activeTab === "bulk-upload" ? "bg-primary text-white shadow-md" : "bg-white text-muted-foreground border border-border hover:bg-muted/50"}`}
            data-testid="admin-tab-bulk-upload"><Upload size={16} />Bulk Upload</button>
          <button onClick={() => setActiveTab("manage")}
            className={`flex items-center gap-2 px-4 py-2.5 rounded-xl text-sm font-medium transition-all ${activeTab === "manage" ? "bg-primary text-white shadow-md" : "bg-white text-muted-foreground border border-border hover:bg-muted/50"}`}
            data-testid="admin-tab-manage"><Settings size={16} />Manage</button>
        </div>

        {activeTab === "analytics" && (
          <div data-testid="admin-analytics-section">
            {analyticsLoading ? (
              <div className="flex items-center justify-center py-20"><div className="animate-spin w-8 h-8 border-2 border-primary border-t-transparent rounded-full"></div></div>
            ) : analytics ? (
              <>
                <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 mb-6" data-testid="analytics-summary-cards">
                  <div className="bg-white rounded-xl p-4 border border-border/40 shadow-sm"><p className="text-xs text-muted-foreground mb-1">Total Users</p><p className="text-2xl font-bold text-foreground" data-testid="analytics-total-users">{analytics.summary.total_users}</p></div>
                  <div className="bg-white rounded-xl p-4 border border-border/40 shadow-sm"><p className="text-xs text-muted-foreground mb-1">Active</p><p className="text-2xl font-bold text-green-600" data-testid="analytics-active-count">{analytics.summary.active}</p><p className="text-[10px] text-muted-foreground">last 7 days</p></div>
                  <div className="bg-white rounded-xl p-4 border border-border/40 shadow-sm"><p className="text-xs text-muted-foreground mb-1">Dormant</p><p className="text-2xl font-bold text-yellow-600" data-testid="analytics-dormant-count">{analytics.summary.dormant}</p><p className="text-[10px] text-muted-foreground">8-30 days</p></div>
                  <div className="bg-white rounded-xl p-4 border border-border/40 shadow-sm"><p className="text-xs text-muted-foreground mb-1">Inactive</p><p className="text-2xl font-bold text-red-500" data-testid="analytics-inactive-count">{analytics.summary.inactive}</p><p className="text-[10px] text-muted-foreground">30+ days</p></div>
                  <div className="bg-white rounded-xl p-4 border border-border/40 shadow-sm"><p className="text-xs text-muted-foreground mb-1">Avg Meals/User</p><p className="text-2xl font-bold text-foreground" data-testid="analytics-avg-meals">{analytics.summary.avg_meals_per_user}</p></div>
                  <div className="bg-white rounded-xl p-4 border border-border/40 shadow-sm"><p className="text-xs text-muted-foreground mb-1">Top Meal</p><p className="text-sm font-semibold text-foreground leading-tight" data-testid="analytics-top-meal">{analytics.summary.most_popular_meal}</p></div>
                </div>
                <div className="bg-white rounded-2xl shadow-lg border border-border/40 overflow-hidden" data-testid="analytics-user-table">
                  <div className="px-5 py-4 border-b border-border/40 flex items-center gap-2">
                    <Users size={18} className="text-primary" /><h2 className="font-semibold text-foreground">User Activity ({analytics.users.length})</h2>
                    <div className="ml-auto flex items-center gap-3">
                      <button onClick={handleResetAllUsers} disabled={resettingUsers} className="text-xs text-orange-600 hover:text-orange-800 flex items-center gap-1 font-medium" data-testid="analytics-reset-btn"><RefreshCw size={12} /> {resettingUsers ? "Resetting..." : "V2 Reset All"}</button>
                      <button onClick={handleCleanupTestUsers} disabled={cleaningUp} className="text-xs text-red-500 hover:text-red-700 flex items-center gap-1" data-testid="analytics-cleanup-btn"><X size={12} /> {cleaningUp ? "Cleaning..." : "Remove test users"}</button>
                      <button onClick={() => fetchAnalytics(adminToken)} className="text-xs text-muted-foreground hover:text-foreground flex items-center gap-1" data-testid="analytics-refresh-btn"><RefreshCw size={12} /> Refresh</button>
                    </div>
                  </div>
                  <div className="hidden sm:grid grid-cols-[1fr_1.5fr_80px_80px_90px_80px] gap-2 px-5 py-2.5 bg-muted/30 text-xs font-medium text-muted-foreground border-b border-border/20">
                    <span>Name</span><span>Email</span><span>Meals</span><span>Actions</span><span>Last Active</span><span>Status</span>
                  </div>
                  <div className="divide-y divide-border/20">
                    {analytics.users.map((user, idx) => {
                      const sc = statusConfig[user.status] || statusConfig.inactive;
                      const isExpanded = expandedUser === idx;
                      return (
                        <div key={user.email} data-testid={`analytics-user-row-${idx}`}>
                          <div className="grid grid-cols-[1fr_auto] sm:grid-cols-[1fr_1.5fr_80px_80px_90px_80px] gap-2 px-5 py-3 items-center hover:bg-muted/20 cursor-pointer transition-colors"
                            onClick={() => setExpandedUser(isExpanded ? null : idx)}>
                            <div className="sm:contents">
                              <div><p className="font-medium text-sm text-foreground truncate">{user.name}</p><p className="text-xs text-muted-foreground sm:hidden truncate">{user.email}</p></div>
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
                          {isExpanded && (
                            <div className="px-5 py-3 bg-muted/10 border-t border-border/10" data-testid={`analytics-user-detail-${idx}`}>
                              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs mb-3">
                                <div><span className="text-muted-foreground">Joined:</span><span className="ml-1 font-medium">{user.created_at}</span></div>
                                <div><span className="text-muted-foreground">Likes:</span><span className="ml-1 font-medium text-green-600">{user.likes}</span></div>
                                <div><span className="text-muted-foreground">Skips:</span><span className="ml-1 font-medium text-red-500">{user.skips}</span></div>
                                <div><span className="text-muted-foreground">Selected:</span><span className="ml-1 font-medium text-primary">{user.meals_selected}</span></div>
                              </div>
                              {user.meal_names && user.meal_names.length > 0 && (
                                <div><p className="text-xs text-muted-foreground mb-1.5">Meals selected:</p>
                                  <div className="flex flex-wrap gap-1.5">{user.meal_names.map((name, i) => (<span key={i} className="text-xs bg-white border border-border/40 px-2 py-0.5 rounded-full">{name}</span>))}</div>
                                </div>
                              )}
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </div>
                  {analytics.users.length === 0 && <div className="py-12 text-center text-muted-foreground text-sm">No users yet</div>}
                </div>
              </>
            ) : <div className="py-12 text-center text-muted-foreground">Failed to load analytics</div>}
          </div>
        )}

        {activeTab === "add-dish" && (
          <div className="bg-white rounded-2xl shadow-lg p-6 sm:p-8 border border-border/40">
            <h2 className="text-xl font-semibold mb-6 flex items-center gap-2"><Plus size={24} className="text-primary" />Add New Dish</h2>
            <form onSubmit={handleSubmitDish} className="space-y-5" data-testid="admin-add-dish-form">
              <div>
                <label className="block text-sm font-medium mb-2">Dish Image *</label>
                <div className="border-2 border-dashed border-border rounded-xl p-4 text-center" data-testid="admin-image-upload-area">
                  {imagePreview ? (
                    <div className="relative">
                      <img src={imagePreview} alt="Preview" className="w-full h-48 object-cover rounded-lg" data-testid="admin-image-preview" />
                      <button type="button" onClick={() => { setImageFile(null); setImagePreview(null); }} className="absolute top-2 right-2 bg-white rounded-full p-1 shadow" data-testid="admin-image-remove-btn"><X size={16} /></button>
                    </div>
                  ) : (
                    <label className="cursor-pointer block py-8"><Upload size={40} className="mx-auto text-muted-foreground mb-2" /><p className="text-muted-foreground">Click to upload image</p>
                      <input type="file" accept="image/*" onChange={handleImageChange} className="hidden" data-testid="admin-image-file-input" />
                    </label>
                  )}
                </div>
              </div>
              <div><label className="block text-sm font-medium mb-2">Meal Name *</label>
                <input type="text" value={dishForm.meal_name} onChange={(e) => setDishForm({...dishForm, meal_name: e.target.value})} className="w-full px-4 py-3 rounded-xl border border-border bg-background focus:ring-2 focus:ring-primary focus:border-transparent outline-none" placeholder="e.g., Paneer Biryani" required data-testid="admin-meal-name-input" /></div>
              <div><label className="block text-sm font-medium mb-2">Components *</label>
                <input type="text" value={dishForm.components} onChange={(e) => setDishForm({...dishForm, components: e.target.value})} className="w-full px-4 py-3 rounded-xl border border-border bg-background focus:ring-2 focus:ring-primary focus:border-transparent outline-none" placeholder="e.g., Rice + Paneer + Raita" required data-testid="admin-components-input" /></div>
              <div className="grid grid-cols-2 gap-4">
                <div><label className="block text-sm font-medium mb-2">Primary Meal Type *</label>
                  <select value={dishForm.primary_meal_type} onChange={(e) => setDishForm({...dishForm, primary_meal_type: e.target.value})} className="w-full px-4 py-3 rounded-xl border border-border bg-background" data-testid="admin-primary-meal-type-select"><option value="Breakfast">Breakfast</option><option value="Lunch">Lunch</option><option value="Dinner">Dinner</option></select></div>
                <div><label className="block text-sm font-medium mb-2">Secondary Type</label>
                  <select value={dishForm.secondary_meal_type} onChange={(e) => setDishForm({...dishForm, secondary_meal_type: e.target.value})} className="w-full px-4 py-3 rounded-xl border border-border bg-background" data-testid="admin-secondary-meal-type-select"><option value="">None</option><option value="Breakfast">Breakfast</option><option value="Lunch">Lunch</option><option value="Dinner">Dinner</option></select></div>
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div><label className="block text-sm font-medium mb-2">Base</label>
                  <select value={dishForm.base} onChange={(e) => setDishForm({...dishForm, base: e.target.value})} className="w-full px-4 py-3 rounded-xl border border-border bg-background" data-testid="admin-base-select"><option value="Rice">Rice</option><option value="Roti">Roti</option><option value="Other">Other</option></select></div>
                <div><label className="block text-sm font-medium mb-2">Cuisine</label>
                  <select value={dishForm.cuisine} onChange={(e) => setDishForm({...dishForm, cuisine: e.target.value})} className="w-full px-4 py-3 rounded-xl border border-border bg-background" data-testid="admin-cuisine-select"><option value="Indian">Indian</option><option value="North Indian">North Indian</option><option value="South Indian">South Indian</option><option value="Indo-Chinese">Indo-Chinese</option><option value="Continental">Continental</option></select></div>
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div><label className="block text-sm font-medium mb-2">Complexity</label>
                  <select value={dishForm.complexity} onChange={(e) => setDishForm({...dishForm, complexity: e.target.value})} className="w-full px-4 py-3 rounded-xl border border-border bg-background" data-testid="admin-complexity-select"><option value="Easy">Easy</option><option value="Medium">Medium</option></select></div>
                <div><label className="block text-sm font-medium mb-2">Prep Time (mins)</label>
                  <input type="number" value={dishForm.prep_time_min} onChange={(e) => setDishForm({...dishForm, prep_time_min: parseInt(e.target.value) || 30})} className="w-full px-4 py-3 rounded-xl border border-border bg-background" min="5" max="120" data-testid="admin-prep-time-input" /></div>
              </div>
              <div><label className="block text-sm font-medium mb-2">Notes / Description</label>
                <textarea value={dishForm.notes} onChange={(e) => setDishForm({...dishForm, notes: e.target.value})} className="w-full px-4 py-3 rounded-xl border border-border bg-background resize-none" rows={3} placeholder="Any special notes..." data-testid="admin-notes-textarea" /></div>
              <div className="flex items-center gap-3">
                <input type="checkbox" id="jain_safe" checked={dishForm.jain_safe} onChange={(e) => setDishForm({...dishForm, jain_safe: e.target.checked})} className="w-5 h-5 rounded border-border text-primary" data-testid="admin-jain-safe-checkbox" />
                <label htmlFor="jain_safe" className="text-sm font-medium">Jain Safe (No onion/garlic)</label>
              </div>
              <div className="border-t border-border/40 pt-5 mt-2">
                <h3 className="text-sm font-semibold text-muted-foreground mb-4 uppercase tracking-wide">Nutrition (per serving ~300g)</h3>
                <div className="grid grid-cols-3 gap-4">
                  <div><label className="block text-sm font-medium mb-2">Calories (kcal)</label>
                    <input type="number" value={dishForm.calories} onChange={(e) => setDishForm({...dishForm, calories: parseInt(e.target.value) || 0})} className="w-full px-4 py-3 rounded-xl border border-border bg-background" min="50" max="800" data-testid="admin-calories-input" /></div>
                  <div><label className="block text-sm font-medium mb-2">Protein (g)</label>
                    <input type="number" value={dishForm.protein} onChange={(e) => setDishForm({...dishForm, protein: parseInt(e.target.value) || 0})} className="w-full px-4 py-3 rounded-xl border border-border bg-background" min="0" max="50" data-testid="admin-protein-input" /></div>
                  <div><label className="block text-sm font-medium mb-2">Diabetic Score (1-5)</label>
                    <select value={dishForm.diabetic_score} onChange={(e) => setDishForm({...dishForm, diabetic_score: parseInt(e.target.value)})} className="w-full px-4 py-3 rounded-xl border border-border bg-background" data-testid="admin-diabetic-score-select">
                      <option value={1}>1 - Avoid</option><option value={2}>2 - Occasional</option><option value={3}>3 - Okay</option><option value={4}>4 - Good</option><option value={5}>5 - Best</option></select></div>
                </div>
              </div>
              <div className="border-t border-border/40 pt-5 mt-2">
                <h3 className="text-sm font-semibold text-muted-foreground mb-4 uppercase tracking-wide">Recipe</h3>
                <div className="space-y-4">
                  <div><label className="block text-sm font-medium mb-2">Ingredients (one per line)</label>
                    <textarea value={dishForm.ingredients} onChange={(e) => setDishForm({...dishForm, ingredients: e.target.value})} className="w-full px-4 py-3 rounded-xl border border-border bg-background resize-none" rows={5} placeholder={"2 cups rice\n1 onion, chopped\nSalt to taste"} data-testid="admin-ingredients-textarea" /></div>
                  <div><label className="block text-sm font-medium mb-2">Steps (one per line)</label>
                    <textarea value={dishForm.steps} onChange={(e) => setDishForm({...dishForm, steps: e.target.value})} className="w-full px-4 py-3 rounded-xl border border-border bg-background resize-none" rows={5} placeholder={"Wash and soak rice.\nHeat oil, add cumin.\nCook until done."} data-testid="admin-steps-textarea" /></div>
                </div>
              </div>
              <Button type="submit" disabled={submitting} className="w-full btn-primary py-6 text-lg rounded-xl gap-2" data-testid="admin-submit-dish-btn">
                {submitting ? (<><div className="animate-spin w-5 h-5 border-2 border-white border-t-transparent rounded-full"></div>Adding Dish...</>) : (<><Plus size={20} />Add Dish to Menu</>)}
              </Button>
            </form>
          </div>
        )}

        {activeTab === "bulk-upload" && (
          <BulkUploadPanel adminToken={adminToken} onSessionExpired={() => {
            localStorage.removeItem("adminToken");
            setAdminToken("");
            setIsAuthenticated(false);
          }} />
        )}

        {activeTab === "manage" && (
          <ManageMealsPanel adminToken={adminToken} />
        )}
      </div>
    </div>
  );
};

export default AdminPage;

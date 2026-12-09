import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  AlertCircle,
  Calendar,
  CheckCircle2,
  Clock,
  Compass,
  ImagePlus,
  Loader2,
  MapPin,
  Sparkles,
  Trash2,
} from "lucide-react";
import { ITEM_CATEGORIES } from "../constants/categories";
import { useAuth } from "../context/AuthContext";
import { apiService } from "../services/api";

export function ItemForm({ mode = "lost" }) {
  const isLost = mode === "lost";
  const { user } = useAuth();

  const today = new Date().toISOString().slice(0, 10);
  const nowTime = new Date().toTimeString().slice(0, 5);

  const [itemName, setItemName] = useState("");
  const [category, setCategory] = useState("electronics");
  const [description, setDescription] = useState("");
  const [eventDate, setEventDate] = useState(today);
  const [eventTime, setEventTime] = useState(nowTime);
  const [location, setLocation] = useState("");
  const [latitude, setLatitude] = useState("");
  const [longitude, setLongitude] = useState("");
  const [additionalNotes, setAdditionalNotes] = useState("");
  const [confidentialColor, setConfidentialColor] = useState("");
  const [confidentialBrand, setConfidentialBrand] = useState("");
  const [confidentialMark, setConfidentialMark] = useState("");
  const [confidentialContents, setConfidentialContents] = useState("");
  const [locating, setLocating] = useState(false);

  const [imageFile, setImageFile] = useState(null);
  const [imagePreview, setImagePreview] = useState(null);

  const [submitting, setSubmitting] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [error, setError] = useState("");
  const [submittedItem, setSubmittedItem] = useState(null);

  useEffect(() => {
    return () => {
      if (imagePreview) URL.revokeObjectURL(imagePreview);
    };
  }, [imagePreview]);

  function handleDetectLocation() {
    if (!navigator.geolocation) {
      setError("Browser geolocation is unavailable; you can enter coordinates manually.");
      return;
    }
    setLocating(true);
    setError("");
    navigator.geolocation.getCurrentPosition(
      (position) => {
        setLatitude(position.coords.latitude.toFixed(6));
        setLongitude(position.coords.longitude.toFixed(6));
        setLocating(false);
      },
      () => {
        setError("Location permission denied. You can still enter optional GPS coordinates manually.");
        setLocating(false);
      },
      { timeout: 6000 }
    );
  }

  function handleImageChange(event) {
    const file = event.target.files?.[0];
    if (!file) return;

    const allowedTypes = ["image/jpeg", "image/png", "image/webp", "image/gif"];
    if (!allowedTypes.includes(file.type)) {
      setError("Please select a JPEG, PNG, WEBP, or GIF image.");
      return;
    }

    if (file.size > 5 * 1024 * 1024) {
      setError("Image size must be 5 MB or smaller.");
      return;
    }

    if (imagePreview) URL.revokeObjectURL(imagePreview);
    setError("");
    setImageFile(file);
    setImagePreview(URL.createObjectURL(file));
  }

  function clearImage() {
    if (imagePreview) URL.revokeObjectURL(imagePreview);
    setImageFile(null);
    setImagePreview(null);
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");

    if (itemName.trim().length < 2) {
      setError("Item name must be at least 2 characters.");
      return;
    }
    if (description.trim().length < 5) {
      setError("Please provide a description of at least 5 characters.");
      return;
    }
    if (location.trim().length < 2) {
      setError("Please specify the location.");
      return;
    }

    const latVal = latitude.trim();
    const lonVal = longitude.trim();
    if ((latVal && !lonVal) || (!latVal && lonVal)) {
      setError("Please provide both latitude and longitude, or leave both empty.");
      return;
    }

    const formData = new FormData();
    formData.append("item_name", itemName.trim());
    formData.append("category", category);
    formData.append("description", description.trim());
    formData.append(isLost ? "lost_date" : "found_date", eventDate);
    formData.append(isLost ? "lost_time" : "found_time", eventTime);
    formData.append("location", location.trim());
    if (latVal && lonVal) {
      formData.append("latitude", latVal);
      formData.append("longitude", lonVal);
    }
    if (additionalNotes.trim()) {
      formData.append("additional_details", JSON.stringify({ notes: additionalNotes.trim() }));
    }
    const confidentialPayload = {};
    if (confidentialColor.trim()) confidentialPayload.color = confidentialColor.trim();
    if (confidentialBrand.trim()) confidentialPayload.brand = confidentialBrand.trim();
    if (confidentialMark.trim()) confidentialPayload.distinctive_mark = confidentialMark.trim();
    if (confidentialContents.trim()) confidentialPayload.contents = confidentialContents.trim();
    if (Object.keys(confidentialPayload).length > 0) {
      formData.append("confidential_details", JSON.stringify(confidentialPayload));
    }
    if (user?.id) formData.append("user_id", user.id);
    if (user?.name) formData.append("reporter_name", user.name);
    if (user?.email) formData.append("reporter_email", user.email);
    if (imageFile) formData.append("image", imageFile);

    setSubmitting(true);
    setUploadProgress(10);
    try {
      const created = isLost
        ? await apiService.reportLostItem(formData, (pct) => setUploadProgress(pct))
        : await apiService.reportFoundItem(formData, (pct) => setUploadProgress(pct));
      setSubmittedItem(created);
      setItemName("");
      setDescription("");
      setLocation("");
      setLatitude("");
      setLongitude("");
      setAdditionalNotes("");
      setConfidentialColor("");
      setConfidentialBrand("");
      setConfidentialMark("");
      setConfidentialContents("");
      clearImage();
    } catch (err) {
      setError(err.message || "Failed to submit report.");
    } finally {
      setSubmitting(false);
    }
  }

  if (submittedItem) {
    return (
      <div className="glass-panel rounded-3xl p-6 sm:p-8 text-center space-y-5">
        <div className="mx-auto w-14 h-14 rounded-2xl bg-emerald-500/15 border border-emerald-500/30 flex items-center justify-center text-emerald-400">
          <CheckCircle2 className="w-8 h-8" />
        </div>
        {/* Confidential Verification Clues (hidden from claimants / public listings) */}
      {!isLost && (
        <div className="rounded-2xl bg-violet-500/5 border border-violet-500/25 p-4 space-y-3">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-violet-300">
              Confidential Ownership Verification Clues (Private · Never Shown Publicly)
            </p>
            <p className="text-[11px] text-slate-400 mt-0.5">
              Used strictly by the Ownership Verification Agent to verify true owners before
              recovery.
            </p>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <input
              type="text"
              value={confidentialColor}
              onChange={(e) => setConfidentialColor(e.target.value)}
              placeholder="Exact colour (e.g. Matte Black)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
            <input
              type="text"
              value={confidentialBrand}
              onChange={(e) => setConfidentialBrand(e.target.value)}
              placeholder="Brand / model (e.g. JanSport / Dell XPS)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
            <input
              type="text"
              value={confidentialMark}
              onChange={(e) => setConfidentialMark(e.target.value)}
              placeholder="Distinctive mark / sticker (e.g. NASA sticker)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
            <input
              type="text"
              value={confidentialContents}
              onChange={(e) => setConfidentialContents(e.target.value)}
              placeholder="Non-sensitive contents (e.g. Blue notebook & charger)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
          </div>
        </div>
      )}

      <div>
          <span className="inline-flex items-center rounded-full bg-emerald-500/10 border border-emerald-500/30 px-3 py-1 text-xs font-medium text-emerald-300">
            Report ID: {submittedItem.id}
          </span>
          <h2 className="mt-3 text-2xl font-bold font-display text-white">
            {isLost ? "Lost Item Report Indexed" : "Found Item Report Indexed"}
          </h2>
          <p className="mt-2 text-sm text-slate-400 max-w-lg mx-auto">
            <strong className="text-slate-200">{submittedItem.item_name}</strong> has been stored,
            encoded with AI embeddings (
            <span className="font-mono text-violet-300">
              {submittedItem.extension_metadata?.image_embedding_ready ? "CLIP + MiniLM" : "MiniLM"}
            </span>
            ), and queued for automated matching.
          </p>
        </div>

        <div className="flex flex-wrap items-center justify-center gap-3 pt-2">
          <Link
            to={
              isLost
                ? `/matches?lost_item_id=${encodeURIComponent(submittedItem.id)}`
                : "/matches"
            }
            className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-blue-600 to-violet-600 px-5 py-2.5 text-sm font-semibold text-white hover:from-blue-500 hover:to-violet-500 transition"
          >
            <Sparkles className="w-4 h-4" />
            {isLost ? "View / Run AI Matches" : "Explore AI Matches"}
          </Link>
          <button
            type="button"
            onClick={() => setSubmittedItem(null)}
            className="rounded-xl bg-white/5 border border-white/10 px-5 py-2.5 text-sm font-semibold text-slate-200 hover:bg-white/10 transition cursor-pointer"
          >
            Submit Another {isLost ? "Lost" : "Found"} Report
          </button>
          <Link
            to="/dashboard"
            className="rounded-xl bg-white/5 border border-white/10 px-5 py-2.5 text-sm font-semibold text-slate-200 hover:bg-white/10 transition"
          >
            Back to Dashboard
          </Link>
        </div>
      </div>
    );
  }

  return (
    <form onSubmit={handleSubmit} className="glass-panel rounded-3xl p-6 sm:p-8 space-y-6">
      {error && (
        <div className="rounded-2xl bg-rose-500/10 border border-rose-500/30 p-4 flex items-start gap-3 text-sm text-rose-200">
          <AlertCircle className="w-5 h-5 text-rose-400 shrink-0 mt-0.5" />
          <span>{error}</span>
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-5">
        {/* Confidential Verification Clues (hidden from claimants / public listings) */}
      {!isLost && (
        <div className="rounded-2xl bg-violet-500/5 border border-violet-500/25 p-4 space-y-3">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-violet-300">
              Confidential Ownership Verification Clues (Private · Never Shown Publicly)
            </p>
            <p className="text-[11px] text-slate-400 mt-0.5">
              Used strictly by the Ownership Verification Agent to verify true owners before
              recovery.
            </p>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <input
              type="text"
              value={confidentialColor}
              onChange={(e) => setConfidentialColor(e.target.value)}
              placeholder="Exact colour (e.g. Matte Black)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
            <input
              type="text"
              value={confidentialBrand}
              onChange={(e) => setConfidentialBrand(e.target.value)}
              placeholder="Brand / model (e.g. JanSport / Dell XPS)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
            <input
              type="text"
              value={confidentialMark}
              onChange={(e) => setConfidentialMark(e.target.value)}
              placeholder="Distinctive mark / sticker (e.g. NASA sticker)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
            <input
              type="text"
              value={confidentialContents}
              onChange={(e) => setConfidentialContents(e.target.value)}
              placeholder="Non-sensitive contents (e.g. Blue notebook & charger)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
          </div>
        </div>
      )}

      <div>
          <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-2">
            Item Name *
          </label>
          <input
            type="text"
            required
            value={itemName}
            onChange={(e) => setItemName(e.target.value)}
            placeholder={isLost ? "e.g. Black Backpack" : "e.g. Dark School Bag"}
            className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-4 py-3 text-sm text-white placeholder:text-slate-500 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/30"
          />
        </div>

        {/* Confidential Verification Clues (hidden from claimants / public listings) */}
      {!isLost && (
        <div className="rounded-2xl bg-violet-500/5 border border-violet-500/25 p-4 space-y-3">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-violet-300">
              Confidential Ownership Verification Clues (Private · Never Shown Publicly)
            </p>
            <p className="text-[11px] text-slate-400 mt-0.5">
              Used strictly by the Ownership Verification Agent to verify true owners before
              recovery.
            </p>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <input
              type="text"
              value={confidentialColor}
              onChange={(e) => setConfidentialColor(e.target.value)}
              placeholder="Exact colour (e.g. Matte Black)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
            <input
              type="text"
              value={confidentialBrand}
              onChange={(e) => setConfidentialBrand(e.target.value)}
              placeholder="Brand / model (e.g. JanSport / Dell XPS)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
            <input
              type="text"
              value={confidentialMark}
              onChange={(e) => setConfidentialMark(e.target.value)}
              placeholder="Distinctive mark / sticker (e.g. NASA sticker)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
            <input
              type="text"
              value={confidentialContents}
              onChange={(e) => setConfidentialContents(e.target.value)}
              placeholder="Non-sensitive contents (e.g. Blue notebook & charger)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
          </div>
        </div>
      )}

      <div>
          <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-2">
            Category *
          </label>
          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-4 py-3 text-sm text-white focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/30"
          >
            {ITEM_CATEGORIES.map((cat) => (
              <option key={cat.value} value={cat.value}>
                {cat.label}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Confidential Verification Clues (hidden from claimants / public listings) */}
      {!isLost && (
        <div className="rounded-2xl bg-violet-500/5 border border-violet-500/25 p-4 space-y-3">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-violet-300">
              Confidential Ownership Verification Clues (Private · Never Shown Publicly)
            </p>
            <p className="text-[11px] text-slate-400 mt-0.5">
              Used strictly by the Ownership Verification Agent to verify true owners before
              recovery.
            </p>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <input
              type="text"
              value={confidentialColor}
              onChange={(e) => setConfidentialColor(e.target.value)}
              placeholder="Exact colour (e.g. Matte Black)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
            <input
              type="text"
              value={confidentialBrand}
              onChange={(e) => setConfidentialBrand(e.target.value)}
              placeholder="Brand / model (e.g. JanSport / Dell XPS)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
            <input
              type="text"
              value={confidentialMark}
              onChange={(e) => setConfidentialMark(e.target.value)}
              placeholder="Distinctive mark / sticker (e.g. NASA sticker)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
            <input
              type="text"
              value={confidentialContents}
              onChange={(e) => setConfidentialContents(e.target.value)}
              placeholder="Non-sensitive contents (e.g. Blue notebook & charger)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
          </div>
        </div>
      )}

      <div>
        <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-2">
          Detailed Description *
        </label>
        <textarea
          required
          rows={4}
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          placeholder="Include color, brand, compartments, stickers, or distinctive features for semantic AI matching..."
          className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-4 py-3 text-sm text-white placeholder:text-slate-500 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/30"
        />
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-5">
        {/* Confidential Verification Clues (hidden from claimants / public listings) */}
      {!isLost && (
        <div className="rounded-2xl bg-violet-500/5 border border-violet-500/25 p-4 space-y-3">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-violet-300">
              Confidential Ownership Verification Clues (Private · Never Shown Publicly)
            </p>
            <p className="text-[11px] text-slate-400 mt-0.5">
              Used strictly by the Ownership Verification Agent to verify true owners before
              recovery.
            </p>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <input
              type="text"
              value={confidentialColor}
              onChange={(e) => setConfidentialColor(e.target.value)}
              placeholder="Exact colour (e.g. Matte Black)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
            <input
              type="text"
              value={confidentialBrand}
              onChange={(e) => setConfidentialBrand(e.target.value)}
              placeholder="Brand / model (e.g. JanSport / Dell XPS)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
            <input
              type="text"
              value={confidentialMark}
              onChange={(e) => setConfidentialMark(e.target.value)}
              placeholder="Distinctive mark / sticker (e.g. NASA sticker)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
            <input
              type="text"
              value={confidentialContents}
              onChange={(e) => setConfidentialContents(e.target.value)}
              placeholder="Non-sensitive contents (e.g. Blue notebook & charger)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
          </div>
        </div>
      )}

      <div>
          <label className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-300 mb-2">
            <Calendar className="w-3.5 h-3.5 text-blue-400" />
            {isLost ? "Lost Date *" : "Found Date *"}
          </label>
          <input
            type="date"
            required
            value={eventDate}
            onChange={(e) => setEventDate(e.target.value)}
            className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-4 py-3 text-sm text-white focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/30"
          />
        </div>

        {/* Confidential Verification Clues (hidden from claimants / public listings) */}
      {!isLost && (
        <div className="rounded-2xl bg-violet-500/5 border border-violet-500/25 p-4 space-y-3">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-violet-300">
              Confidential Ownership Verification Clues (Private · Never Shown Publicly)
            </p>
            <p className="text-[11px] text-slate-400 mt-0.5">
              Used strictly by the Ownership Verification Agent to verify true owners before
              recovery.
            </p>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <input
              type="text"
              value={confidentialColor}
              onChange={(e) => setConfidentialColor(e.target.value)}
              placeholder="Exact colour (e.g. Matte Black)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
            <input
              type="text"
              value={confidentialBrand}
              onChange={(e) => setConfidentialBrand(e.target.value)}
              placeholder="Brand / model (e.g. JanSport / Dell XPS)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
            <input
              type="text"
              value={confidentialMark}
              onChange={(e) => setConfidentialMark(e.target.value)}
              placeholder="Distinctive mark / sticker (e.g. NASA sticker)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
            <input
              type="text"
              value={confidentialContents}
              onChange={(e) => setConfidentialContents(e.target.value)}
              placeholder="Non-sensitive contents (e.g. Blue notebook & charger)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
          </div>
        </div>
      )}

      <div>
          <label className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-300 mb-2">
            <Clock className="w-3.5 h-3.5 text-violet-400" />
            {isLost ? "Lost Time *" : "Found Time *"}
          </label>
          <input
            type="time"
            required
            value={eventTime}
            onChange={(e) => setEventTime(e.target.value)}
            className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-4 py-3 text-sm text-white focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/30"
          />
        </div>

        {/* Confidential Verification Clues (hidden from claimants / public listings) */}
      {!isLost && (
        <div className="rounded-2xl bg-violet-500/5 border border-violet-500/25 p-4 space-y-3">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-violet-300">
              Confidential Ownership Verification Clues (Private · Never Shown Publicly)
            </p>
            <p className="text-[11px] text-slate-400 mt-0.5">
              Used strictly by the Ownership Verification Agent to verify true owners before
              recovery.
            </p>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <input
              type="text"
              value={confidentialColor}
              onChange={(e) => setConfidentialColor(e.target.value)}
              placeholder="Exact colour (e.g. Matte Black)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
            <input
              type="text"
              value={confidentialBrand}
              onChange={(e) => setConfidentialBrand(e.target.value)}
              placeholder="Brand / model (e.g. JanSport / Dell XPS)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
            <input
              type="text"
              value={confidentialMark}
              onChange={(e) => setConfidentialMark(e.target.value)}
              placeholder="Distinctive mark / sticker (e.g. NASA sticker)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
            <input
              type="text"
              value={confidentialContents}
              onChange={(e) => setConfidentialContents(e.target.value)}
              placeholder="Non-sensitive contents (e.g. Blue notebook & charger)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
          </div>
        </div>
      )}

      <div>
          <label className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-300 mb-2">
            <MapPin className="w-3.5 h-3.5 text-cyan-400" />
            {isLost ? "Last Seen Location *" : "Found Location *"}
          </label>
          <input
            type="text"
            required
            value={location}
            onChange={(e) => setLocation(e.target.value)}
            placeholder="e.g. Science Hall Atrium"
            className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-4 py-3 text-sm text-white placeholder:text-slate-500 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/30"
          />
        </div>
      </div>

      {/* Optional GPS coordinates & additional notes */}
      <div className="rounded-2xl bg-slate-900/50 border border-slate-800/80 p-4 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          {/* Confidential Verification Clues (hidden from claimants / public listings) */}
      {!isLost && (
        <div className="rounded-2xl bg-violet-500/5 border border-violet-500/25 p-4 space-y-3">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-violet-300">
              Confidential Ownership Verification Clues (Private · Never Shown Publicly)
            </p>
            <p className="text-[11px] text-slate-400 mt-0.5">
              Used strictly by the Ownership Verification Agent to verify true owners before
              recovery.
            </p>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <input
              type="text"
              value={confidentialColor}
              onChange={(e) => setConfidentialColor(e.target.value)}
              placeholder="Exact colour (e.g. Matte Black)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
            <input
              type="text"
              value={confidentialBrand}
              onChange={(e) => setConfidentialBrand(e.target.value)}
              placeholder="Brand / model (e.g. JanSport / Dell XPS)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
            <input
              type="text"
              value={confidentialMark}
              onChange={(e) => setConfidentialMark(e.target.value)}
              placeholder="Distinctive mark / sticker (e.g. NASA sticker)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
            <input
              type="text"
              value={confidentialContents}
              onChange={(e) => setConfidentialContents(e.target.value)}
              placeholder="Non-sensitive contents (e.g. Blue notebook & charger)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
          </div>
        </div>
      )}

      <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-300">
              Geographic Coordinates (Optional — Boosts Location Matching)
            </p>
            <p className="text-[11px] text-slate-500">
              Used for Haversine distance calculation in kilometers.
            </p>
          </div>
          <button
            type="button"
            onClick={handleDetectLocation}
            disabled={locating}
            className="inline-flex items-center gap-1.5 rounded-xl bg-blue-500/10 border border-blue-500/30 px-3 py-1.5 text-xs font-medium text-blue-300 hover:bg-blue-500/20 disabled:opacity-50 cursor-pointer"
          >
            {locating ? (
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
            ) : (
              <Compass className="w-3.5 h-3.5" />
            )}
            Use Current Location
          </button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <input
            type="number"
            step="any"
            min="-90"
            max="90"
            value={latitude}
            onChange={(e) => setLatitude(e.target.value)}
            placeholder="Latitude (e.g. 37.7749)"
            className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-blue-500 focus:outline-none"
          />
          <input
            type="number"
            step="any"
            min="-180"
            max="180"
            value={longitude}
            onChange={(e) => setLongitude(e.target.value)}
            placeholder="Longitude (e.g. -122.4194)"
            className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-blue-500 focus:outline-none"
          />
          <input
            type="text"
            value={additionalNotes}
            onChange={(e) => setAdditionalNotes(e.target.value)}
            placeholder="Extra note / brand / tag (optional)"
            className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-blue-500 focus:outline-none"
          />
        </div>
      </div>

      {/* Confidential Verification Clues (hidden from claimants / public listings) */}
      {!isLost && (
        <div className="rounded-2xl bg-violet-500/5 border border-violet-500/25 p-4 space-y-3">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-violet-300">
              Confidential Ownership Verification Clues (Private · Never Shown Publicly)
            </p>
            <p className="text-[11px] text-slate-400 mt-0.5">
              Used strictly by the Ownership Verification Agent to verify true owners before
              recovery.
            </p>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <input
              type="text"
              value={confidentialColor}
              onChange={(e) => setConfidentialColor(e.target.value)}
              placeholder="Exact colour (e.g. Matte Black)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
            <input
              type="text"
              value={confidentialBrand}
              onChange={(e) => setConfidentialBrand(e.target.value)}
              placeholder="Brand / model (e.g. JanSport / Dell XPS)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
            <input
              type="text"
              value={confidentialMark}
              onChange={(e) => setConfidentialMark(e.target.value)}
              placeholder="Distinctive mark / sticker (e.g. NASA sticker)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
            <input
              type="text"
              value={confidentialContents}
              onChange={(e) => setConfidentialContents(e.target.value)}
              placeholder="Non-sensitive contents (e.g. Blue notebook & charger)"
              className="w-full rounded-xl bg-slate-950/80 border border-slate-700/80 px-3.5 py-2.5 text-xs text-white placeholder:text-slate-500 focus:border-violet-500 focus:outline-none"
            />
          </div>
        </div>
      )}

      <div>
        <label className="block text-xs font-semibold uppercase tracking-wider text-slate-300 mb-2">
          Item Photo (Optional, max 5 MB · Processed with CLIP)
        </label>
        {imagePreview ? (
          <div className="relative rounded-2xl overflow-hidden border border-slate-700 bg-slate-950/90 p-3 flex flex-col sm:flex-row items-center gap-4">
            <img
              src={imagePreview}
              alt="Selected preview"
              className="w-full sm:w-36 h-36 object-cover rounded-xl"
            />
            <div className="flex-1 min-w-0 text-sm">
              <p className="font-medium text-white truncate">{imageFile?.name}</p>
              <p className="text-xs text-slate-400 mt-1">
                {imageFile ? `${(imageFile.size / 1024).toFixed(1)} KB` : ""} · Ready for upload &amp;
                CLIP embedding
              </p>
              <button
                type="button"
                onClick={clearImage}
                className="mt-3 inline-flex items-center gap-1.5 rounded-lg bg-rose-500/15 border border-rose-500/30 px-3 py-1.5 text-xs font-medium text-rose-300 hover:bg-rose-500/25 cursor-pointer"
              >
                <Trash2 className="w-3.5 h-3.5" />
                Remove photo
              </button>
            </div>
          </div>
        ) : (
          <label className="flex flex-col items-center justify-center rounded-2xl border-2 border-dashed border-slate-700/90 bg-slate-950/50 px-6 py-8 text-center hover:border-blue-500/60 hover:bg-slate-900/50 transition cursor-pointer">
            <ImagePlus className="w-8 h-8 text-blue-400 mb-2" />
            <span className="text-sm font-medium text-slate-200">
              Click to upload an item image
            </span>
            <span className="mt-1 text-xs text-slate-500">PNG, JPG, WEBP, or GIF up to 5 MB</span>
            <input
              type="file"
              accept="image/jpeg,image/png,image/webp,image/gif"
              onChange={handleImageChange}
              className="sr-only"
            />
          </label>
        )}
      </div>

      {submitting && (
        <div className="space-y-2 rounded-2xl bg-blue-500/10 border border-blue-500/25 p-4">
          <div className="flex items-center justify-between text-xs text-blue-200">
            <span>
              {uploadProgress < 95
                ? "Uploading item & photo..."
                : "Generating CLIP & MiniLM AI embeddings..."}
            </span>
            <span className="font-mono">{uploadProgress}%</span>
          </div>
          <div className="h-2 w-full rounded-full bg-slate-900 overflow-hidden">
            <div
              className="h-full rounded-full bg-gradient-to-r from-blue-500 to-violet-500 transition-all duration-300"
              style={{ width: `${uploadProgress}%` }}
            />
          </div>
        </div>
      )}

      <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-4 pt-2 border-t border-slate-800/80">
        <p className="inline-flex items-center gap-2 text-xs text-slate-400">
          <Sparkles className="w-4 h-4 text-violet-400 shrink-0" />
          Automatically indexed with CLIP + SentenceTransformers for AI matching.
        </p>

        <button
          type="submit"
          disabled={submitting}
          className={`inline-flex items-center justify-center gap-2 rounded-xl px-6 py-3 text-sm font-semibold text-white shadow-lg transition cursor-pointer disabled:opacity-60 ${
            isLost
              ? "bg-gradient-to-r from-blue-600 to-violet-600 hover:from-blue-500 hover:to-violet-500 shadow-blue-600/25"
              : "bg-gradient-to-r from-cyan-600 to-blue-600 hover:from-cyan-500 hover:to-blue-500 shadow-cyan-600/25"
          }`}
        >
          {submitting && <Loader2 className="w-4 h-4 animate-spin" />}
          {submitting
            ? "Indexing Report..."
            : isLost
            ? "Submit Lost Item Report"
            : "Submit Found Item Report"}
        </button>
      </div>
    </form>
  );
}

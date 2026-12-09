export const ITEM_CATEGORIES = [
  { value: "electronics", label: "Electronics" },
  { value: "documents", label: "Documents & IDs" },
  { value: "accessories", label: "Accessories" },
  { value: "bags", label: "Bags & Backpacks" },
  { value: "keys", label: "Keys" },
  { value: "clothing", label: "Clothing" },
  { value: "jewelry", label: "Jewelry & Watches" },
  { value: "other", label: "Other" },
];

export function formatCategoryLabel(value) {
  const match = ITEM_CATEGORIES.find((cat) => cat.value === value);
  return match ? match.label : value || "Other";
}

export function formatDateTimeDisplay(dateStr, timeStr) {
  if (!dateStr) return "Date not specified";
  return timeStr ? `${dateStr} at ${timeStr}` : dateStr;
}


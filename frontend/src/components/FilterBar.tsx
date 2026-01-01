import React, { useState, useEffect, useRef } from "react";
import { DigestFilters } from "../hooks/useDigests";

interface FilterBarProps {
  filters: DigestFilters;
  onFilterChange: (filters: DigestFilters) => void;
}

export const FilterBar: React.FC<FilterBarProps> = ({ filters, onFilterChange }) => {
  const [tagInput, setTagInput] = useState(filters.tag ?? "");
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    setTagInput(filters.tag ?? "");
  }, [filters.tag]);

  const handleTagChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const value = e.target.value;
    setTagInput(value);
    if (debounceRef.current) clearTimeout(debounceRef.current);
    debounceRef.current = setTimeout(() => {
      onFilterChange({ ...filters, tag: value || undefined });
    }, 300);
  };

  const handleDateFromChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    onFilterChange({ ...filters, dateFrom: e.target.value || undefined });
  };

  const handleDateToChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    onFilterChange({ ...filters, dateTo: e.target.value || undefined });
  };

  return (
    <div className="filter-bar" style={{ display: "flex", gap: "1rem", padding: "1rem", background: "#f5f5f5" }}>
      <label>
        <span>Specialty / Tag</span>
        <input
          type="text"
          className="filter-bar__tag-input"
          placeholder="e.g. cardiology"
          value={tagInput}
          onChange={handleTagChange}
        />
      </label>
      <label>
        <span>From</span>
        <input
          type="date"
          className="filter-bar__date-from"
          value={filters.dateFrom ?? ""}
          onChange={handleDateFromChange}
        />
      </label>
      <label>
        <span>To</span>
        <input
          type="date"
          className="filter-bar__date-to"
          value={filters.dateTo ?? ""}
          onChange={handleDateToChange}
        />
      </label>
    </div>
  );
};

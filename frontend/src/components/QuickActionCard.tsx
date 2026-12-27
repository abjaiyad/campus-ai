import type { LucideIcon } from "lucide-react";

interface QuickActionCardProps {
  icon: LucideIcon;
  title: string;
  description: string;
  question: string;
  onSelect: (question: string) => void;
}

export function QuickActionCard({
  icon: Icon,
  title,
  description,
  question,
  onSelect,
}: QuickActionCardProps) {
  return (
    <button
      className="quick-action-card"
      onClick={() => onSelect(question)}
    >
      <span className="quick-action-icon" aria-hidden="true">
        <Icon size={22} />
      </span>
      <span>
        <strong>{title}</strong>
        <small>{description}</small>
      </span>
    </button>
  );
}

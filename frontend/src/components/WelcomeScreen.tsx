import {
  BriefcaseBusiness,
  Building2,
  GraduationCap,
  Library,
} from "lucide-react";
import type { QuickAction } from "../types";
import { QuickActionCard } from "./QuickActionCard";

interface WelcomeScreenProps {
  quickActions: QuickAction[];
  onQuestion: (question: string) => void;
}

const descriptions = [
  "Start your application and see the process.",
  "Browse available programs and subjects.",
  "Learn about campus services and spaces.",
  "Find placement training and career help.",
];

const icons = [GraduationCap, Library, Building2, BriefcaseBusiness];

export function WelcomeScreen({
  quickActions,
  onQuestion,
}: WelcomeScreenProps) {
  return (
    <section className="welcome-screen" aria-labelledby="welcome-heading">
      <div className="welcome-logo" aria-hidden="true">
        <GraduationCap size={38} />
      </div>
      <h1 id="welcome-heading">How can I help you?</h1>
      <p className="welcome-subtitle">Your personal campus assistant.</p>
      <div className="quick-action-grid">
        {quickActions.map((action, index) => (
          <QuickActionCard
            key={action.id}
            icon={icons[index] ?? GraduationCap}
            title={action.title}
            description={descriptions[index] ?? ""}
            question={action.question}
            onSelect={onQuestion}
          />
        ))}
      </div>
      <p className="demo-disclaimer">
        Demo only: College details are fictional. Verify before real use.
      </p>
    </section>
  );
}

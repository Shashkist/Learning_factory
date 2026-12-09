import { useState } from "react";

import { useI18n } from "./i18n";

const KEY = "lf-course";
const DEFAULT = "multi-engineering";

/** The course the teacher looks at, kept in the browser and shared by the class table and live sessions. */
export function useCourse(): [string, (c: string) => void] {
  const [course, set] = useState(() => {
    try {
      return window.localStorage.getItem(KEY) === "java" ? "java" : DEFAULT;
    } catch {
      return DEFAULT;
    }
  });
  const choose = (c: string) => {
    set(c);
    try {
      window.localStorage.setItem(KEY, c);
    } catch {
      /* storage unavailable: the choice lasts for this page only */
    }
  };
  return [course, choose];
}

/** The query value: nothing for the manager's default course. */
export const courseParam = (course: string): string | null => (course === "java" ? course : null);

export function CourseSwitch({ course, onChange }: { course: string; onChange: (c: string) => void }) {
  const { t } = useI18n();
  return (
    <label>
      {t("admin.course.switch")}
      <select value={course} onChange={(e) => onChange(e.target.value)}>
        <option value="multi-engineering">{t("course.multi-engineering")}</option>
        <option value="java">{t("course.java")}</option>
      </select>
    </label>
  );
}

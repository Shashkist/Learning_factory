import { act, renderHook } from "@testing-library/react";

import { courseParam, useCourse } from "./CourseSwitch";

beforeEach(() => window.localStorage.clear());

test("the default course asks for nothing; java is asked for by name", () => {
  expect(courseParam("multi-engineering")).toBeNull();
  expect(courseParam("java")).toBe("java");
});

test("the choice is kept in the browser and read back by the next load", () => {
  const first = renderHook(() => useCourse());
  expect(first.result.current[0]).toBe("multi-engineering");
  act(() => first.result.current[1]("java"));
  expect(first.result.current[0]).toBe("java");
  first.unmount();
  expect(renderHook(() => useCourse()).result.current[0]).toBe("java");
});

test("an unknown stored value falls back to the default", () => {
  window.localStorage.setItem("lf-course", "cobol");
  expect(renderHook(() => useCourse()).result.current[0]).toBe("multi-engineering");
});

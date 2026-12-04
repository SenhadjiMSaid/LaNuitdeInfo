import { useEffect, useState } from "react";
import { readTours, type SavedTour } from "@/lib/my-tours";

/** The visits and quizzes remembered by this browser (empty on the server and first render). */
export function useMyTours(): SavedTour[] {
  const [tours, setTours] = useState<SavedTour[]>([]);
  useEffect(() => {
    const update = () => setTours(readTours());
    update();
    window.addEventListener("musee-parcours", update);
    window.addEventListener("storage", update);
    return () => {
      window.removeEventListener("musee-parcours", update);
      window.removeEventListener("storage", update);
    };
  }, []);
  return tours;
}

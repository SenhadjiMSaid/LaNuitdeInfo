import { useMutation, useQuery } from "@tanstack/react-query";
import { Link, createFileRoute } from "@tanstack/react-router";
import { ArrowLeft, ArrowRight, Check, ExternalLink, RotateCcw, X } from "lucide-react";
import { useEffect, useState } from "react";
import { MuseumError } from "@/components/museum/MuseumStates";
import {
  AUDIENCES,
  TourBreadcrumb,
  TourError,
  TourFooter,
  TourImage,
  TourLoading,
  TourPage,
  TourStatus,
} from "@/components/museum/TourParts";
import { cssVars } from "@/components/museum/museum-context";
import { getRoomColor } from "@/data/museum";
import { rememberTour } from "@/lib/my-tours";
import { getActivity, submitActivity, type Activity, type SubmitResult } from "@/lib/api";

// A quiz created by the MCP tool create_educational_activity. Answers are corrected by the server.
export const Route = createFileRoute("/quiz/$id")({
  head: () => ({
    meta: [
      { title: "Quiz — Musée 2046" },
      { name: "description", content: "Testez vos connaissances sur les réussites du Musée 2046." },
      { property: "og:title", content: "Quiz — Musée 2046" },
      {
        property: "og:description",
        content: "Testez vos connaissances sur les réussites du Musée 2046.",
      },
      { property: "og:type", content: "website" },
      { name: "robots", content: "noindex" },
    ],
  }),
  component: QuizPage,
  errorComponent: MuseumError,
});

const DIFFICULTY: Record<string, string> = { easy: "Facile", medium: "Moyen", hard: "Difficile" };
const pad = (n: number) => String(n).padStart(2, "0");

function QuizPage() {
  const { id } = Route.useParams();
  const query = useQuery({ queryKey: ["activity", id], queryFn: () => getActivity(id), retry: 1 });
  const loadedTitle = query.data?.activity.title;
  useEffect(() => {
    if (loadedTitle) rememberTour({ kind: "quiz", id, title: loadedTitle });
  }, [id, loadedTitle]);
  return (
    <TourPage>
      <TourBreadcrumb current="Quiz" />
      {query.isPending ? (
        <TourLoading />
      ) : query.isError ? (
        <TourError error={query.error} onRetry={() => void query.refetch()} />
      ) : (
        <Quiz id={id} activity={query.data.activity} />
      )}
    </TourPage>
  );
}

interface SavedResult {
  answers: Record<number, number[]>;
  result: SubmitResult;
}

// The corrected quiz stays in this tab, so opening an achievement and coming back keeps the result.
const resultKey = (id: string) => `musee-2046-quiz-${id}`;

function Quiz({ id, activity }: { id: string; activity: Activity }) {
  const [step, setStep] = useState(-1);
  const [answers, setAnswers] = useState<Record<number, number[]>>({});
  const [saved, setSaved] = useState<SavedResult | null>(null);
  useEffect(() => {
    try {
      const value = window.sessionStorage.getItem(resultKey(id));
      if (value) setSaved(JSON.parse(value) as SavedResult);
    } catch {
      /* nothing saved */
    }
  }, [id]);
  const submit = useMutation({
    onSuccess: (result) => {
      try {
        window.sessionStorage.setItem(resultKey(id), JSON.stringify({ answers, result }));
      } catch {
        /* private mode */
      }
    },
    mutationFn: () =>
      submitActivity(
        id,
        activity.questions.map((question) => ({
          question_id: question.id,
          selected: answers[question.id] ?? [],
        })),
      ),
  });
  const restart = () => {
    window.sessionStorage.removeItem(resultKey(id));
    setSaved(null);
    setAnswers({});
    setStep(-1);
    submit.reset();
  };

  if (submit.data)
    return (
      <Result
        id={id}
        activity={activity}
        result={submit.data}
        answers={answers}
        onRestart={restart}
      />
    );
  if (saved)
    return (
      <Result
        id={id}
        activity={activity}
        result={saved.result}
        answers={saved.answers}
        onRestart={restart}
      />
    );

  if (step < 0) {
    return (
      <>
        <header className="tour-hero">
          <p className="eyebrow">Activité éducative · Quiz</p>
          <h1>{activity.title}</h1>
          <div className="tour-chips">
            <span className="expo-tag">
              {DIFFICULTY[activity.difficulty] ?? activity.difficulty}
            </span>
            <span className="expo-tag">{AUDIENCES[activity.audience] ?? activity.audience}</span>
            <span className="expo-tag">{activity.questions.length} questions</span>
          </div>
        </header>

        {activity.learning_objectives.length > 0 && (
          <section className="tour-panel" aria-labelledby="quiz-objectives">
            <h2 id="quiz-objectives">Objectifs</h2>
            <ul>
              {activity.learning_objectives.map((objective) => (
                <li key={objective}>{objective}</li>
              ))}
            </ul>
          </section>
        )}
        {activity.includes_imagined_content && (
          <p className="tour-warning">
            Ce quiz parle aussi de scénarios imaginés par le musée : ils ne décrivent pas des faits
            réels.
          </p>
        )}

        {activity.achievements.length > 0 && (
          <section className="tour-section" aria-labelledby="quiz-achievements">
            <h2 id="quiz-achievements" className="tour-section-title">
              Les réussites étudiées
            </h2>
            <div className="tour-cards">
              {activity.achievements.map((a) => (
                <Link
                  key={a.id}
                  className="tour-card"
                  to="/expo/$id"
                  params={{ id: a.id }}
                  search={{ quiz: id }}
                  style={cssVars({ "--room-color": getRoomColor(a.room.id) })}
                >
                  <TourImage a={a} />
                  <span>
                    <em>{a.year}</em>
                    <strong>{a.title}</strong>
                    <TourStatus a={a} />
                  </span>
                </Link>
              ))}
            </div>
          </section>
        )}

        <button
          className="primary-button tour-start"
          type="button"
          onClick={() => setStep(0)}
          disabled={!activity.questions.length}
        >
          Commencer le quiz <ArrowRight size={18} aria-hidden="true" />
        </button>
      </>
    );
  }

  const question = activity.questions[step];
  if (!question) return null;
  const selected = answers[question.id] ?? [];
  const multiple = question.kind === "multiple_choice";
  const toggle = (index: number) =>
    setAnswers((previous) => ({
      ...previous,
      [question.id]: multiple
        ? selected.includes(index)
          ? selected.filter((value) => value !== index)
          : [...selected, index]
        : [index],
    }));
  const last = step === activity.questions.length - 1;

  return (
    <section key={question.id} className="tour-question" aria-labelledby="quiz-question">
      <div className="tour-progress" aria-hidden="true">
        {activity.questions.map((item, index) => (
          <span key={item.id} className={index <= step ? "is-done" : ""} />
        ))}
      </div>
      <p className="eyebrow">
        Question {pad(step + 1)} / {pad(activity.questions.length)} · {question.achievement_title}
      </p>
      <h1 id="quiz-question">{question.prompt}</h1>
      {multiple && <p className="tour-hint">Plusieurs réponses possibles.</p>}
      <div
        className="tour-choices"
        role={multiple ? "group" : "radiogroup"}
        aria-labelledby="quiz-question"
      >
        {question.choices.map((choice, index) => {
          const on = selected.includes(index);
          return (
            <button
              key={`${index}-${choice}`}
              type="button"
              role={multiple ? "checkbox" : "radio"}
              aria-checked={on}
              className={`tour-choice ${on ? "is-selected" : ""}`}
              onClick={() => toggle(index)}
            >
              <span aria-hidden="true">{String.fromCharCode(65 + index)}</span>
              {choice}
            </button>
          );
        })}
      </div>
      {submit.isError && <p className="tour-error-text">{(submit.error as Error).message}</p>}
      <div className="tour-question-nav">
        <button className="tour-button" type="button" onClick={() => setStep(step - 1)}>
          <ArrowLeft size={16} aria-hidden="true" /> Précédent
        </button>
        {last ? (
          <button
            className="primary-button"
            type="button"
            disabled={submit.isPending}
            onClick={() => {
              const missing = activity.questions.filter((item) => !answers[item.id]?.length).length;
              if (
                missing &&
                !window.confirm(`${missing} question(s) sans réponse. Valider quand même ?`)
              )
                return;
              submit.mutate();
            }}
          >
            {submit.isPending ? "Correction…" : "Valider mes réponses"}
            <Check size={18} aria-hidden="true" />
          </button>
        ) : (
          <button className="primary-button" type="button" onClick={() => setStep(step + 1)}>
            Suivant <ArrowRight size={18} aria-hidden="true" />
          </button>
        )}
      </div>
    </section>
  );
}

function scoreMessage(percent: number) {
  if (percent >= 100)
    return "Parcours sans faute : vous connaissez ces souvenirs du futur sur le bout des doigts.";
  if (percent >= 67) return "Très beau voyage : quelques détails restent à revoir.";
  if (percent >= 34)
    return "Bon début : relisez les explications ci-dessous et retentez l’aventure.";
  return "Le temps est un maître patient : explorez les réussites, puis recommencez.";
}

function Dial({ percent }: { percent: number }) {
  const radius = 80;
  const circumference = 2 * Math.PI * radius;
  const value = Math.max(0, Math.min(100, percent));
  return (
    <svg viewBox="0 0 200 200" className="tour-dial" role="img" aria-label={`Score : ${value} %`}>
      <circle cx="100" cy="100" r={radius} fill="none" stroke="var(--line)" strokeWidth="6" />
      {value > 0 && (
        <circle
          cx="100"
          cy="100"
          r={radius}
          fill="none"
          stroke="var(--lunar-400)"
          strokeWidth="6"
          strokeLinecap="round"
          strokeDasharray={`${(value / 100) * circumference} ${circumference}`}
          transform="rotate(-90 100 100)"
        />
      )}
      <text x="100" y="114" textAnchor="middle" fill="var(--ink-100)" fontSize="42">
        {value}%
      </text>
    </svg>
  );
}

function Result({
  id,
  activity,
  result,
  answers,
  onRestart,
}: {
  id: string;
  activity: Activity;
  result: SubmitResult;
  answers: Record<number, number[]>;
  onRestart: () => void;
}) {
  return (
    <>
      <header className="tour-hero tour-result">
        <p className="eyebrow">Résultat</p>
        <Dial percent={Math.round(result.percent)} />
        <h1>
          {result.score} sur {result.max_score}
        </h1>
        <p>{scoreMessage(result.percent)}</p>
      </header>
      <ol className="tour-corrections">
        {activity.questions.map((question, index) => {
          const correction = result.results.find((item) => item.question_id === question.id);
          const mine = answers[question.id] ?? [];
          return (
            <li key={question.id} className={correction?.correct ? "is-right" : "is-wrong"}>
              <p className="tour-correction-head">
                <span>Question {pad(index + 1)}</span>
                {correction &&
                  (correction.correct ? (
                    <strong>
                      <Check size={16} aria-hidden="true" /> Juste
                    </strong>
                  ) : (
                    <strong>
                      <X size={16} aria-hidden="true" /> À revoir
                    </strong>
                  ))}
              </p>
              <h2>{question.prompt}</h2>
              <p className="tour-hint">
                Votre réponse :{" "}
                {mine.length ? mine.map((value) => question.choices[value]).join(", ") : "aucune"}
              </p>
              {correction && (
                <p className="tour-answer">
                  Bonne réponse :{" "}
                  {correction.correct_choices.map((value) => question.choices[value]).join(", ")}
                </p>
              )}
              {correction?.explanation && <p>{correction.explanation}</p>}
              <div className="tour-links">
                {correction?.achievement_id && (
                  <Link
                    to="/expo/$id"
                    params={{ id: correction.achievement_id }}
                    search={{ quiz: id }}
                  >
                    Voir la réussite · {question.achievement_title}
                  </Link>
                )}
                {question.source_urls.map((url) => (
                  <a key={url} href={url} target="_blank" rel="noopener noreferrer">
                    {sourceHost(url)} <ExternalLink size={13} aria-hidden="true" />
                    <span className="sr-only"> (nouvel onglet)</span>
                  </a>
                ))}
              </div>
            </li>
          );
        })}
      </ol>
      <TourFooter>
        <button className="primary-button" type="button" onClick={onRestart}>
          <RotateCcw size={18} aria-hidden="true" /> Recommencer
        </button>
      </TourFooter>
    </>
  );
}

function sourceHost(url: string) {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return "Source";
  }
}

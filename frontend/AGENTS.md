<!-- LOVABLE:BEGIN -->
> [!IMPORTANT]
> This project is connected to [Lovable](https://lovable.dev). Avoid rewriting
> published git history — force pushing, or rebasing/amending/squashing commits
> that are already pushed — as it rewrites history on Lovable's side and the
> user will likely lose their project history.
>
> Commits you push to the connected branch sync back to Lovable and show up in
> the editor, so keep the branch in a working state.

## What Lovable manages

Rules outside this block are the project's own. Change the pieces below in
Lovable, not by hand. With the [Lovable MCP](https://mcp.lovable.dev)
connected, `send_message` asks Lovable to do it; otherwise ask the user to
use the editor.

- **Database.** Do not add or edit `supabase/migrations/` or `drizzle/`.
  Ask Lovable to change the schema.
- **Generated files.** Do not edit a file whose header says it is automatically
  generated.
- **AI gateway.** Keep model calls on Lovable's gateway, and keep
  `LOVABLE_API_KEY` out of browser code.
- **Connectors.** Lovable provides native connectors. `list_connectors` shows
  which are enabled; `add_connector` only returns the dashboard link. When a
  connector is enabled, calls go through the connector gateway and need
  `LOVABLE_API_KEY`. When Lovable does not provide one, users can bring their
  own key and store it in Secrets.
- **Secrets.** Lovable manages them. Do not put secret values in the repo.
<!-- LOVABLE:END -->

## Time passage
- Keep the introduction at the index route with `ssr: false` and a lazy-loaded R3F scene, so browser rendering never executes during SSR.
- Keep deterministic journey phases and accessibility rules in the plain TypeScript journey module; the scene uses one frame stepper and a paused GSAP dolly timeline.
- Read the 3D palette from global semantic CSS tokens and generate clock engraving textures locally; no runtime third-party 3D assets are required.
- Route completed clock journeys to the uploaded museum hall at `/museum`; personalized AI endings retain an explicit museum-entry link so generated messages remain readable.
- Generate museum ending messages in a server function through the AI Gateway Responses stream, consume the stream to completion, and leave descriptions unpersisted; this keeps model access server-only without adding a CMS.
- Use the dev-only `window.__timePassage.seek(seconds)` to verify the live journey at each phase without waiting for software-rendered animation.

## Uploaded museum
- Keep imported museum presentation in `src/components/museum` with JavaScript checking disabled and typed TanStack leaf routes; this preserves the source JSX without replacing the app router or pinned framework packages.
- Keep the museum shell client-rendered and its R3F scene lazy-loaded; browser accessibility preferences and WebGL must never execute during SSR.
- Scope the original museum CSS and palette to `.museum-shell` in global styles, and resolve semantic palette tokens inside the scene; this preserves the uploaded layout without changing the clock introduction.
- Import the sanitized static exhibition catalog as bundled content and serve original photos through asset pointers; the source contains no database or user accounts.

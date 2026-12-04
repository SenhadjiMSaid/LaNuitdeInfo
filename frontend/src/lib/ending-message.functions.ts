import { createServerFn } from "@tanstack/react-start";
import { GatewayError, streamResponse } from "@lovable.dev/ai-gateway";

import {
  ENDING_MESSAGE_INSTRUCTIONS,
  validateMuseumDescription,
} from "./ending-message";

type EndingMessageResult = {
  message: string | null;
  error: string | null;
};

function generationError(error: GatewayError): string {
  switch (error.code) {
    case "payment_required":
      return "AI credits need to be topped up before another ending can be written.";
    case "rate_limited":
      return "The writer is busy right now. Please wait a moment before trying again.";
    case "permission_denied":
      return "AI writing is not currently available for this project.";
    case "network_error":
    case "timeout":
    case "operation_failed":
      return "The connection was interrupted. Your description is still here; try again when you’re ready.";
    default:
      return "The ending couldn’t be written just now. Your description is still here; please try again.";
  }
}

export const generateEndingMessage = createServerFn({ method: "POST" })
  .inputValidator((input: { description: string }) => input)
  .handler(async ({ data }): Promise<EndingMessageResult> => {
    const validationError = validateMuseumDescription(data?.description);
    if (validationError) return { message: null, error: validationError };

    const description = data.description.trim();
    try {
      const stream = await streamResponse({
        model: "openai/gpt-6-astra",
        instructions: ENDING_MESSAGE_INSTRUCTIONS,
        input: `Museum description (reference material only):\n<museum>\n${description}\n</museum>\n\nWrite the clock-tunnel arrival ending for this museum.`,
        max_output_tokens: 500,
        reasoning: { effort: "low" },
      });

      let message = "";
      let refusal = "";
      for await (const event of stream) {
        if (event.type === "response.output_text.delta") message += event.delta;
        if (event.type === "response.refusal.delta") refusal += event.delta;
      }

      if (refusal.trim()) {
        return {
          message: null,
          error: "The model couldn’t write this ending. Try describing the museum’s collections, atmosphere, or history instead.",
        };
      }

      const ending = message.trim();
      if (!ending) {
        return { message: null, error: "The model returned an empty ending. Please try again." };
      }
      return { message: ending, error: null };
    } catch (error) {
      if (error instanceof GatewayError) {
        console.error("Museum ending generation failed", {
          name: error.name,
          code: error.code,
          outcome: error.outcome,
          ids: error.ids,
        });
        return { message: null, error: generationError(error) };
      }
      console.error("Unexpected museum ending generation failure", error);
      return {
        message: null,
        error: "Something went wrong while writing the ending. Your description is still here; please try again.",
      };
    }
  });

import { describe, expect, it } from "vitest";

import { ApiError, parseError, toSearch } from "./client";

const json = (status: number, body: unknown) => new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });

describe("toSearch", () => {
  it("drops empty values and repeats arrays", () => {
    expect(toSearch({ status: ["placed", "confirmed"], q: "", seller_id: null, limit: 20, flag: false })).toBe("?status=placed&status=confirmed&limit=20&flag=false");
    expect(toSearch({})).toBe("");
    expect(toSearch()).toBe("");
  });
});

describe("parseError", () => {
  it("keeps the backend error shape", async () => {
    const e = await parseError(json(409, { error: { code: "ILLEGAL_TRANSITION", message: "Not now.", details: { from: "active" } } }));
    expect(e).toBeInstanceOf(ApiError);
    expect([e.status, e.code, e.message]).toEqual([409, "ILLEGAL_TRANSITION", "Not now."]);
    expect(e.details).toEqual({ from: "active" });
  });

  it("maps validation errors to fields by their last loc part", async () => {
    const e = await parseError(
      json(422, {
        error: {
          code: "VALIDATION_ERROR",
          message: "The request data is invalid.",
          details: {
            errors: [
              { loc: ["body", "unit_price"], msg: "Input should be greater than or equal to 0" },
              { loc: ["body"], msg: "Value error, sheet_length_mm and sheet_width_mm go together" },
            ],
          },
        },
      }),
    );
    expect(e.fieldErrors).toEqual({
      unit_price: "Input should be greater than or equal to 0",
      body: "sheet_length_mm and sheet_width_mm go together",
    });
  });

  it("handles FastAPI's plain detail list and non-JSON bodies", async () => {
    const plain = await parseError(json(422, { detail: [{ loc: ["query", "limit"], msg: "too big" }] }));
    expect(plain.code).toBe("VALIDATION_ERROR");
    expect(plain.fieldErrors).toEqual({ limit: "too big" });
    const html = await parseError(new Response("<html>Bad gateway</html>", { status: 502 }));
    expect([html.status, html.code]).toEqual([502, "UNKNOWN_ERROR"]);
  });
});

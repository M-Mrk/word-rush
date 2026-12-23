import createClient from "openapi-fetch/src/index.js";
import type { paths } from "#lib/api/schema.d.ts";

export const client = createClient<paths>();

/** Auth types — mirrors backend Pydantic schemas. */

export interface UserRegisterRequest {
  email: string;
  password: string;
  role?: "user" | "admin";
}

export interface UserLoginRequest {
  email: string;
  password: string;
}

export interface UserResponse {
  id: string;
  email: string;
  role: "user" | "admin";
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: "bearer";
  expires_in: number;
}

// Shape of the user stored in the session (encrypted cookie).
declare module '#auth-utils' {
  interface User {
    id: string
    name: string | null
    email: string | null
    avatarUrl: string | null
  }
}

export {}

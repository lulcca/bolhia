import { db } from '../db'
import { users } from '../db/schema'

interface GitHubProfile {
  id: number
  email: string | null
  name: string | null
  login: string
  avatar_url: string
}

/** Creates the user on first login and refreshes name/email/avatar on later ones. */
export async function upsertGitHubUser(profile: GitHubProfile) {
  const values = {
    githubId: profile.id,
    email: profile.email,
    name: profile.name ?? profile.login,
    avatarUrl: profile.avatar_url
  }

  const [user] = await db
    .insert(users)
    .values(values)
    .onConflictDoUpdate({ target: users.githubId, set: { ...values, updatedAt: new Date() } })
    .returning()

  return user!
}

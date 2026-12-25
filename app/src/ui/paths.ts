/** The phone app serves pages from its own root. The desktop build points at the folders of the cloned repository. */
const READER = import.meta.env.VITE_READER ?? '/reader'
const COVERS = import.meta.env.VITE_COVERS ?? '/covers'

export const pageImage = (book: string, page: number) => `${READER}/${book}/${page}.webp`
export const coverImage = (book: string) => `${COVERS}/${book}.jpg`

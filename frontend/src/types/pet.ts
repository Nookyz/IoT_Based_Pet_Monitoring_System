export interface Pet {
  id: number;
  name: string;
  created_at: string;
  // Changes with every new photo. null: no photo.
  photo_updated_at: string | null;
}

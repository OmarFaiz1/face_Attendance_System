# face_recog.py
import os
import numpy as np
from facenet_pytorch import MTCNN, InceptionResnetV1
from PIL import Image
import torch

ENC_PATH = os.path.join("data", "encodings", "encodings.npz")
DATASET_DIR = os.path.join("data", "dataset")

class FaceRecognizer:
    def __init__(self, device=None):
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.mtcnn = MTCNN(image_size=160, margin=14, keep_all=False, device=self.device)
        self.model = InceptionResnetV1(pretrained='vggface2').eval().to(self.device)
        self.known_names = []
        self.known_embeddings = []
        os.makedirs(os.path.dirname(ENC_PATH), exist_ok=True)
        os.makedirs(DATASET_DIR, exist_ok=True)
        self._load_encodings()

    def _load_encodings(self):
        if os.path.exists(ENC_PATH):
            data = np.load(ENC_PATH, allow_pickle=True)
            self.known_names = data['names'].tolist()
            emb_obj = data['embeddings']
            self.known_embeddings = []
            for student in emb_obj.tolist():
                student_embs = [np.array(e) for e in student]
                self.known_embeddings.append(student_embs)
        else:
            self.known_names = []
            self.known_embeddings = []

    def _save_encodings(self):
        emb_to_save = np.array([np.array(student, dtype=object) for student in self.known_embeddings], dtype=object)
        np.savez(ENC_PATH, names=np.array(self.known_names, dtype=object), embeddings=emb_to_save)

    def image_to_embedding(self, pil_image):
        face = self.mtcnn(pil_image)
        if face is None:
            return None
        with torch.no_grad():
            if face.ndimension() == 3:
                face = face.unsqueeze(0)
            face = face.to(self.device)
            embedding = self.model(face)
        emb = embedding[0].cpu().numpy()
        emb = emb / np.linalg.norm(emb)
        return emb

    def enroll_multi(self, pil_images, student_id, duplicate_threshold=0.8):
        embeddings = []
        for im in pil_images:
            emb = self.image_to_embedding(im)
            if emb is None:
                return False, "Face not detected in one of the enrollment photos. Ensure it's clear."
            embeddings.append(emb)

        for i, student_embs in enumerate(self.known_embeddings):
            dists = []
            for e_new in embeddings:
                for e_old in student_embs:
                    dists.append(np.linalg.norm(e_new - e_old))
            if dists and min(dists) < duplicate_threshold:
                existing_name = self.known_names[i]
                if existing_name != student_id:
                    return False, f"This person appears enrolled as '{existing_name}'. Use that id or contact admin."
                else:
                    self.known_embeddings[i].extend(embeddings)
                    self._save_images_for(student_id, pil_images)
                    self._save_encodings()
                    return True, "Enrollment updated: additional angles added."

        self.known_names.append(student_id)
        self.known_embeddings.append(embeddings)
        self._save_images_for(student_id, pil_images)
        self._save_encodings()
        return True, "Enrolled successfully."

    def match(self, pil_image, threshold=0.8):
        emb = self.image_to_embedding(pil_image)
        if emb is None:
            return None, None, "No face detected"
        if len(self.known_embeddings) == 0:
            return None, None, "No enrolled faces yet"

        best_name = None
        best_dist = float('inf')
        for i, student_embs in enumerate(self.known_embeddings):
            for e in student_embs:
                d = np.linalg.norm(emb - e)
                if d < best_dist:
                    best_dist = d
                    best_name = self.known_names[i]
        if best_dist < threshold:
            return best_name, float(best_dist), "matched"
        else:
            return None, float(best_dist), "no match"

    def get_student_images(self, student_id):
        imgs = []
        base = os.path.join(DATASET_DIR)
        prefix = f"{student_id}__"
        for fname in sorted(os.listdir(base)):
            if fname.startswith(prefix):
                p = os.path.join(base, fname)
                try:
                    from base64 import b64encode
                    with open(p, 'rb') as f:
                        data = f.read()
                        imgs.append(f"data:image/jpeg;base64,{b64encode(data).decode('utf-8')}")
                except Exception:
                    continue
        return imgs

    def _save_images_for(self, student_id, pil_images):
        os.makedirs(DATASET_DIR, exist_ok=True)
        existing = [f for f in os.listdir(DATASET_DIR) if f.startswith(f"{student_id}__")]
        start = len(existing) + 1
        for i, im in enumerate(pil_images, start=start):
            fname = os.path.join(DATASET_DIR, f"{student_id}__{i}.jpg")
            im.save(fname)

    def delete_student(self, student_id):
        if student_id not in self.known_names:
            return False
        idx = self.known_names.index(student_id)
        self.known_names.pop(idx)
        self.known_embeddings.pop(idx)
        self._save_encodings()
        for f in os.listdir(DATASET_DIR):
            if f.startswith(f"{student_id}__"):
                try:
                    os.remove(os.path.join(DATASET_DIR, f))
                except Exception:
                    pass
        return True
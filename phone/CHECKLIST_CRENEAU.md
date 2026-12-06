# Créneau de mesure P5 — dimanche 6 déc., 9h–12h (15 min devant le jury)

## La veille / le matin
- [ ] Téléphone **chargé à 100 %**, **froid** (aucun test dans l'heure qui précède).
- [ ] **Play Protect réactivé**, appli **TFLiteBenchmark désinstallée**.
- [ ] Dernière version de **CoastEye** installée (modèle final INT8).
- [ ] Laptop et téléphone sur le **même Wi-Fi** ; débogage sans fil actif.
- [ ] **Wattmètre USB** dans le sac (le jury le demande pour l'énergie).
- [ ] Vidéo de secours de la démo sur le laptop.

## Juste avant de passer (2 min)
1. Fermer **toutes** les applis sur le téléphone (y compris CoastEye).
2. Paramètres → Affichage → Veille : **Jamais** (pendant la mesure uniquement).
3. Ouvrir un terminal sur le laptop et taper :
   ```bash
   cd ~/Greenhakathon/phone
   ```

## Connecter le téléphone (sans Claude)
**Option A — câble USB (le plus simple, pour vitesse / latence / RAM / température)**
```bash
tools/platform-tools/adb devices        # doit afficher UNE ligne qui finit par "device"
```
Si le téléphone demande « Autoriser le débogage USB ? » → **Autoriser**.

**Option B — Wi-Fi (obligatoire pour le wattmètre : le câble du téléphone va alors au chargeur)**
1. Brancher le câble USB au laptop, puis :
   ```bash
   tools/platform-tools/adb tcpip 5555
   ```
2. Trouver l'IP du téléphone : Paramètres → À propos du téléphone → Tous les paramètres → État → **Adresse IP** (ex. 172.20.10.6).
3. Débrancher le câble du laptop, puis :
   ```bash
   tools/platform-tools/adb connect 172.20.10.6:5555     # remplacer par l'IP du téléphone
   tools/platform-tools/adb devices                       # UNE seule ligne "device"
   ```
⚠️ S'il y a **deux** lignes (USB + Wi-Fi), débrancher le câble ou faire `tools/platform-tools/adb disconnect`.

## Devant le jury (≈ 5 min)
**1. Vitesse, latence, RAM, taille, température** — modèle final INT8, CPU 4 threads, 640×640 (~1 min) :
```bash
python3 phone_bench.py models/final_int8.tflite --threads 4
```
Le script envoie le modèle et l'outil officiel sur le téléphone, mesure 300 images et affiche un tableau.
À montrer : **FPS** (≈ 12, cible ≥ 10), **latence p95** (≈ 94 ms, cible < 150), **RAM**, taille 3,2 Mo, **Thermal Status 0**.

**2. Énergie avec le wattmètre** (téléphone à 100 %, wattmètre entre chargeur et téléphone, connexion Wi-Fi option B) :
1. Lancer la même commande. Pendant les **15 premières secondes** (repos) : noter les **W au repos**.
2. Pendant le calcul (le reste) : noter les **W en charge**.
3. Relancer avec les deux valeurs, le script calcule J/image et FPS/W et les enregistre :
   ```bash
   python3 phone_bench.py models/final_int8.tflite --threads 4 --watts-idle 1.2 --watts-load 3.4   # vos valeurs
   ```
   (À la main : W net = charge − repos · J/image = W net ÷ FPS · FPS/W = FPS ÷ W charge.)

**3. Démo** : ouvrir CoastEye → « Images drone » (▶ pour changer d'image) puis « Caméra » ;
sur le laptop, ouvrir `http://<ip-du-téléphone>:8080` dans le navigateur.

**Les résultats** sont enregistrés dans `results/final_int8_cpu4t.json` (à montrer si le jury demande la preuve).

## Ce qu'il faut dire (chiffres mesurés)
- Modèle final **INT8 3,2 Mo** : **aucune perte de précision** (mask mAP50-95 0,549 vs 0,546 en .pt ; pycocotools 0,521 vs 0,522).
- **12,1 FPS, p95 94 ms** avec le modèle final (benchmark officiel LiteRT, réseau seul).
- Appli complète (caméra + masques + serveur web) : **~8 FPS**, 100 % sur le téléphone, hors ligne.
- Courbe précision–latence–énergie : **INT8 CPU meilleur sur tous les axes** (GPU plus lent, pas d'accélérateur IA exploitable).
- Énergie sans wattmètre (batterie, 22 min, modèle final) : 2,95 W, 0,25 J/image, 4,0 FPS/W (estimation ±15–20 %).
- Téléphone ≈ **8–16× plus rapide** que le Raspberry Pi 3B+ sur la même chaîne complète.

## Si quelque chose casse
- `adb` ne voit plus le téléphone : déverrouiller, même Wi-Fi, refaire `adb connect`.
- FPS anormalement bas : téléphone chaud ou en charge → débrancher, attendre 10 min.
- Démo qui plante : passer la vidéo de secours.

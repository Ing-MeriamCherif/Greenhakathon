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
3. Sur le laptop :
   ```bash
   cd ~/Greenhakathon/phone
   tools/platform-tools/adb connect <ip-du-téléphone>:5555
   tools/platform-tools/adb devices          # une ligne qui finit par "device"
   ```

## Devant le jury (≈ 5 min)
**Vitesse, latence, RAM, taille, température** — modèle final INT8, CPU 4 threads, 640×640 :
```bash
python3 phone_bench.py models/final_int8.tflite --threads 4
```
À montrer : FPS (cible ≥ 10), latence p95 (cible < 150 ms), RAM, taille 3,2 Mo, Thermal Status 0.

**Énergie avec le wattmètre** (téléphone à 100 %, wattmètre entre chargeur et téléphone) :
1. Noter les **W au repos** (écran allumé, rien ne tourne), ~30 s.
2. Lancer la mesure ci-dessus et noter les **W pendant le calcul**.
3. Calcul : W net = calcul − repos · J/image = W net ÷ FPS · FPS/W = FPS ÷ W calcul.

**Démo** : ouvrir CoastEye → mode « Images drone » puis « Caméra » ; montrer la page `http://<ip>:8080` sur le laptop.

## Ce qu'il faut dire (chiffres mesurés)
- Modèle final **INT8 3,2 Mo** : **aucune perte de précision** (mask mAP50-95 0,549 vs 0,546 en .pt ; pycocotools 0,521 vs 0,522).
- **12,1 FPS, p95 94 ms** avec le modèle final (benchmark officiel LiteRT, réseau seul).
- Appli complète (caméra + masques + serveur web) : **~8 FPS**, 100 % sur le téléphone, hors ligne.
- Courbe précision–latence–énergie : **INT8 CPU meilleur sur tous les axes** (GPU plus lent, pas d'accélérateur IA exploitable).
- Énergie sans wattmètre (estimation batterie) : 2,9 W, 0,25 J/image.
- Téléphone ≈ **8–16× plus rapide** que le Raspberry Pi 3B+ sur la même chaîne complète.

## Si quelque chose casse
- `adb` ne voit plus le téléphone : déverrouiller, même Wi-Fi, refaire `adb connect`.
- FPS anormalement bas : téléphone chaud ou en charge → débrancher, attendre 10 min.
- Démo qui plante : passer la vidéo de secours.

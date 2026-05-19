# JMerise - Outil de Modélisation Merise

Application Java pour la modélisation Merise (MCD/MLD).

## Prérequis

- Java 8 ou supérieur (Java 21 recommandé)
- Vérifier l'installation : `java -version`

## Lancement de l'application

### Méthode 1 : Script de lancement (recommandé)
```bash
./lancer_jmerise.sh
```

### Méthode 2 : Ligne de commande directe
```bash
cd /home/nayops/Documents/strate/JMERISEV_FGP
java -jar JMerise.jar
```

### Méthode 3 : Depuis n'importe quel répertoire
```bash
java -jar /home/nayops/Documents/strate/JMERISEV_FGP/JMerise.jar
```

## Résolution de problèmes

### Si l'application ne démarre pas

1. **Vérifier Java** :
   ```bash
   java -version
   ```
   Si Java n'est pas installé :
   ```bash
   sudo apt update
   sudo apt install default-jdk
   ```

2. **Vérifier les permissions** :
   ```bash
   chmod +x JMerise.jar
   chmod +x lancer_jmerise.sh
   ```

3. **Lancer avec affichage des erreurs** :
   ```bash
   java -jar JMerise.jar 2>&1 | tee jmerise.log
   ```

### Si l'interface graphique ne s'affiche pas

L'application nécessite un environnement graphique (X11 ou Wayland).

Pour vérifier :
```bash
echo $DISPLAY  # Doit afficher quelque chose si X11 est configuré
```

### Utilisation sur serveur distant (avec X11 forwarding)

```bash
ssh -X user@server
cd /home/nayops/Documents/strate/JMERISEV_FGP
java -jar JMerise.jar
```

## Fonctionnalités

- Création et édition de Modèles Conceptuels de Données (MCD)
- Génération de Modèles Logiques de Données (MLD) depuis MCD
- Éditeur SQL intégré
- Vérification et validation de modèles
- Export/Import de modèles (.mcd)

## Fichiers inclus

- `JMerise.jar` - Application principale
- `exemple.mcd` - Exemple de modèle Merise
- `fgpdrc` - Configuration/Données du projet
- `Images/` - Ressources graphiques de l'interface

## Notes

- L'application est compilée (pas de code source disponible)
- Compatible avec Java 8+
- Interface graphique Java Swing/AWT
- Format de fichier : Java serialization (.mcd)


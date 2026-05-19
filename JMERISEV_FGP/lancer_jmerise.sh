#!/bin/bash
# Script pour lancer JMerise
# Usage: ./lancer_jmerise.sh

cd "$(dirname "$0")"

# Vérifier si Java est installé
if ! command -v java &> /dev/null; then
    echo "❌ Java n'est pas installé sur ce système."
    echo "Installez Java avec: sudo apt install default-jdk"
    exit 1
fi

# Afficher la version Java
echo "Java détecté:"
java -version

echo ""
echo "🚀 Lancement de JMerise..."
echo ""

# Lancer l'application
java -jar JMerise.jar

# Code de retour
if [ $? -eq 0 ]; then
    echo ""
    echo "✅ JMerise s'est terminé correctement."
else
    echo ""
    echo "❌ Erreur lors de l'exécution de JMerise."
    exit 1
fi


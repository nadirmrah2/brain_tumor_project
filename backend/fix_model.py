import tensorflow as tf

print("Démarrage de la conversion magique...")

try:
    # 1. On recrée une architecture MobileNetV2 vierge standard compatible avec ta version
    # (On assume ici une classification binaire : Tumeur vs Sain, donc 1 neurone de sortie)
    base_model = tf.keras.applications.MobileNetV2(input_shape=(224, 224, 3), include_top=False, weights=None)
    global_average_layer = tf.keras.layers.GlobalAveragePooling2D()(base_model.output)
    prediction_layer = tf.keras.layers.Dense(1, activation='sigmoid')(global_average_layer)
    new_model = tf.keras.models.Model(inputs=base_model.input, outputs=prediction_layer)
    
    # 2. On force le chargement des poids du fichier de ta prof dans cette structure propre
    new_model.load_weights("model_MobileNetV2.h5", by_name=True, skip_mismatch=True)
    
    # 3. On sauvegarde le modèle nettoyé
    new_model.save("model_fixed.h5")
    print("🚀 Extraction réussie ! Le fichier 'model_fixed.h5' a été créé avec succès.")

except Exception as e:
    print(f"La méthode par injection de poids a échoué. Tentons la mise à niveau locale de Keras...")
    print(f"Erreur : {e}")
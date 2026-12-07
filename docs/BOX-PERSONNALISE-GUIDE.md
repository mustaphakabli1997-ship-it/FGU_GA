# BOX PERSONNALISÉ — Thème Shopify (Online Store 2.0)

Guide d’installation, de configuration et de test. Toute la boutique est en français : la vitrine et les réglages de l’éditeur de thème.

---

## 1. Contenu livré

| Élément | Emplacement |
|---|---|
| Thème prêt à importer | `dist/box-personnalise-theme.zip` |
| Sources du thème | `box-personnalise-theme/` |
| Ce guide | `docs/BOX-PERSONNALISE-GUIDE.md` |

Le thème est complet : Liquid, modèles JSON, sections modulaires, CSS et JavaScript sans dépendance externe. Tout se règle dans l’éditeur de thème.

### Pages

- **Page d’accueil unique** (`templates/index.json`), dans cet ordre :
  1. barre d’annonces et en-tête avec le logo DMT ;
  2. hero : « Votre idée. Notre savoir-faire. » et le bouton « Découvrir nos modèles », qui fait défiler jusqu’à la grille ;
  3. présentation courte de la marque ;
  4. **grille unique de tous les produits**, sans catégories ;
  5. atelier de personnalisation : choix du modèle, envoi de l’image, instructions, puis commande ;
  6. « Comment ça marche » en 4 étapes ;
  7. **Fabrication sur mesure** : le délai de 10 jours ;
  8. qualité et confiance ;
  9. pied de page.
- **Page modèle** (`product.json`) : galerie, personnalisation, puis bouton de commande Codleform.
- Pages techniques en français : recherche, page, blog, article, 404, mot de passe, carte cadeau et comptes clients.
- `/collections` renvoie vers la grille de l’accueil, et `/collections/...` affiche la même grille unique, sans navigation par catégorie.
- **`/cart` n’est pas un panier** : la page explique que la commande passe par le formulaire et renvoie vers les modèles.

### Identité de marque

- Les couleurs viennent de la palette fournie : noir, blanc, bleu électrique `#00DEF7`, rose néon `#FE008D` et violet cyber `#3A0068`. Elles sont réglables dans *Paramètres du thème › Couleurs*.
- La typographie combine une police large, majuscule et grasse pour les titres, et une police **script au pinceau** pour les accents, comme sur le visuel fourni.
- **Le logo n’est pas modifié** : le fichier original (`assets/logo-dmt.jpg`) est livré tel quel. Seul le CSS le cadre en emblème rond. Pour utiliser une autre version, par exemple un PNG détouré, allez dans *Paramètres du thème › Logo et identité*.

---

## 2. Installation

1. Dans Shopify, ouvrez **Boutique en ligne › Thèmes › Ajouter un thème › Importer un fichier ZIP**.
2. Choisissez `box-personnalise-theme.zip`.
3. Ouvrez **Personnaliser** et vérifiez la page d’accueil, puis une page produit.
4. Installez et configurez **Codleform** (section 4), puis faites **la commande test obligatoire** (section 5).
5. Publiez le thème seulement quand la commande test est conforme.

---

## 3. Produits (dynamiques)

- La grille affiche **tous les produits de la boutique** par défaut. Pour n’afficher qu’une sélection, choisissez une collection dans la section *Nos modèles* de l’éditeur.
- Chaque carte affiche :
  - l’image principale, avec la deuxième image au survol ;
  - le titre et le prix ;
  - une description courte ;
  - le badge « Personnalisable » ;
  - **« Préparation : 10 jours »** ;
  - le bouton **« Personnaliser ce modèle »**.
- **Description courte** : si vous créez un métachamp produit `custom.short_description` (texte sur une ligne), il est utilisé. Sinon, le thème reprend le début de la description du produit.
- **Image facultative** : par défaut, une image de référence est obligatoire pour commander. Pour un produit qui n’en a pas besoin, ajoutez la balise produit `image-facultative` (ou `sans-image`).
- **Délai** : modifiez-le dans *Paramètres du thème › Personnalisation › Délai de préparation*. Il change partout : cartes, fenêtre de personnalisation, page modèle, section Fabrication et barre d’annonces. Dans les textes, le mot `[jours]` est remplacé automatiquement par ce délai.

---

## 4. Commande : Codleform uniquement

Le thème ne contient **aucun** bouton « Ajouter au panier », panier, tiroir de panier, page panier, accès au checkout Shopify, paiement en ligne, PayPal, Shop Pay ni « Acheter maintenant ».

Le parcours client est le suivant : **choisir un modèle → envoyer son design → ajouter ses instructions → remplir le formulaire Codleform → valider la commande.**

### Comment le thème s’intègre à Codleform

La page modèle contient le formulaire produit Shopify standard : `form[action*="/cart/add"]`, `input[name="id"]` et un bouton `name="add"`. C’est le formulaire que les applications de commande à la livraison, dont Codleform, détectent et interceptent pour ouvrir leur propre formulaire.

- Le thème **ne recrée pas** Codleform et **n’utilise aucune API inventée** de Codleform.
- Le thème **bloque toujours l’envoi natif de ce formulaire au panier**, pour qu’aucun client ne puisse arriver au panier ou au checkout.
- Avant l’ouverture de Codleform, le thème vérifie que l’image est bien envoyée, si elle est obligatoire, et qu’aucun envoi n’est en cours. Sinon, il affiche un message à côté du champ et Codleform ne s’ouvre pas.
- Depuis la page d’accueil (fenêtre « Personnaliser ce modèle » ou atelier), le bouton **« Commander ce modèle »** ouvre la page du modèle avec la personnalisation déjà remplie, puis **ouvre automatiquement Codleform**. Ce comportement se désactive dans *Paramètres du thème › Commande (Codleform)*.

### Réglages dans Codleform

1. Activez Codleform **sur les pages produit**, en mode qui remplace ou intercepte le bouton du formulaire produit.
2. **Désactivez le bouton « Ajouter au panier » et le « Buy now »** que l’application proposerait.
3. Si Codleform affiche **son propre bouton** au lieu d’intercepter celui du thème, indiquez son sélecteur CSS dans *Paramètres du thème › Commande (Codleform) › Bouton qui ouvre Codleform (sélecteur CSS)*. Le thème vérifiera alors la personnalisation avant d’ouvrir le formulaire.
4. Si Codleform affiche déjà un **bouton fixe en bas d’écran**, désactivez celui du thème dans la section *Page modèle › Barre « Commander » fixe sur mobile*.
5. Facultatif et recommandé : ajoutez dans Codleform un **champ texte « Personnalisation »** ou « Remarque », puis indiquez son sélecteur dans *Paramètres du thème › Commande (Codleform) › Champ Codleform à pré-remplir*. Le thème y écrit automatiquement le lien de l’image et les instructions du client.

---

## 5. L’image de référence : comment elle arrive dans la commande

### L’envoi est réel

Quand le client choisit une image :

1. Le thème vérifie le format (JPG, JPEG, PNG ou WEBP) et la taille (15 Mo par défaut, réglable).
2. Le fichier est **envoyé à Shopify** par le mécanisme natif d’envoi de fichiers des propriétés de produit (`/cart/add.js` en `multipart/form-data`). Shopify stocke le fichier sur son CDN et renvoie son adresse.
3. La ligne de panier technique créée par cet envoi est **supprimée immédiatement** (`/cart/change.js`, quantité 0). Le client n’a donc ni panier ni article ajouté. Une sécurité supprime aussi, au chargement suivant, une ligne restée par erreur (coupure réseau, onglet fermé).
4. Le thème vérifie que l’image est réellement accessible sur le CDN Shopify, puis affiche « Votre modèle personnalisé est prêt à être envoyé avec votre commande. »

**Aucun message de succès n’est affiché sans un envoi réel.** En cas d’erreur (réseau, fichier trop lourd, serveur), un message clair s’affiche avec un bouton « Réessayer ».

Le client peut prévisualiser, remplacer ou supprimer son image et ajouter ses instructions. La personnalisation est mémorisée 12 heures dans son navigateur, pour qu’elle ne se perde pas entre l’accueil et la page modèle.

### Trois canaux vers la commande

Le fonctionnement interne de Codleform n’est pas documenté publiquement. Le thème transmet donc la personnalisation par trois canaux :

| Canal | Ce qui est transmis | Où le retrouver |
|---|---|---|
| Propriétés de ligne du formulaire produit | `Image de référence` (lien) et `Instructions` | Dans la ligne de commande, **si Codleform reprend les propriétés de ligne** |
| Adresse de la page (paramètre `bp_design`) | Lien de l’image | Dans l’attribut ou la note `full_url` / « URL » que Codleform enregistre avec la commande |
| Champ de remarque Codleform (si configuré) | « Image de référence : lien — Instructions : … » | Dans le champ remarque de la commande |

### Commande test obligatoire avant publication

1. Ouvrez la boutique en aperçu et cliquez sur **« Personnaliser ce modèle »** sur un produit.
2. Envoyez une image et écrivez une instruction, puis cliquez sur **« Commander ce modèle »**.
3. Vérifiez que **Codleform s’ouvre** et remplissez le formulaire.
4. Dans l’admin, ouvrez la commande et vérifiez que **le lien de l’image** et les instructions y figurent, par au moins un des trois canaux. Ouvrez le lien : vous devez voir l’image envoyée.
5. Vérifiez aussi qu’une commande **sans image** est bloquée pour un produit sans la balise `image-facultative`.

Si le lien n’apparaît dans aucun canal, configurez le champ de remarque (section 4, point 5). Ce canal ne dépend que du formulaire Codleform lui-même.

---

## 6. Limites connues (à lire)

- **Événements d’analyse** : l’envoi passe techniquement par un ajout au panier immédiatement annulé. Les outils de suivi (pixel Meta, Google, etc.) peuvent donc enregistrer un événement « ajout au panier » à chaque envoi d’image. Tenez-en compte dans vos statistiques publicitaires, ou excluez cet événement.
- **Confidentialité** : le lien de l’image est une adresse CDN Shopify difficile à deviner, mais publique pour qui la connaît. Comme il est aussi placé dans l’adresse de la page (`bp_design`) pour que Codleform l’enregistre, il peut apparaître dans vos outils d’analyse. Vous pouvez désactiver ce canal dans *Paramètres du thème › Commande (Codleform) › Ajouter le lien de l’image dans l’adresse de la page*. Dans ce cas, le champ de remarque devient indispensable.
- **Checkout Shopify** : le thème ne donne aucun accès au checkout, mais Shopify garde techniquement cette page au niveau de la plateforme. Pour que le seul mode de commande soit Codleform, ne configurez aucun moyen de paiement en ligne et laissez Codleform gérer la commande.
- **Applications qui ajoutent leur propre panier ou bouton « Acheter »** (par exemple certaines applications d’upsell) : ne les installez pas, sinon elles réintroduiraient un parcours panier.
- **Délais** : seul le **délai de préparation** est affiché. Le thème n’invente aucun délai de livraison.
- **Comptes clients** : des modèles « comptes classiques » sont fournis. Si la boutique utilise les nouveaux comptes clients de Shopify, ces pages sont gérées par Shopify.

---

## 7. Réglages utiles (éditeur de thème)

- *Paramètres du thème › Personnalisation* :
  - délai de préparation ;
  - image obligatoire ;
  - taille maximale ;
  - longueur des instructions ;
  - tous les textes de l’envoi d’image ;
  - texte « Fabrication sur mesure ».
- *Paramètres du thème › Commande (Codleform)* :
  - textes des boutons ;
  - ouverture automatique ;
  - sélecteur du bouton Codleform ;
  - lien dans l’adresse ;
  - champ de remarque.
- *Paramètres du thème › Contact et réseaux* : WhatsApp (format international, par exemple `213555123456`), téléphone, e-mail, Instagram, Facebook et TikTok.
- Chaque section de l’accueil se modifie, se déplace ou se masque dans l’éditeur.

---

## 8. Vérifications effectuées

- **Theme Check** de Shopify (`@shopify/theme-check-node`) : 0 erreur, 0 avertissement.
- Rendu local de toutes les pages avec un moteur Liquid, puis **63 tests automatisés dans Chromium**, sur ordinateur et sur iPhone 13 :
  - textes exigés (hero, cartes, délai de 10 jours, textes de l’envoi d’image) ;
  - absence de « ajouter au panier », « acheter maintenant », checkout, PayPal, Shop Pay et de lien vers `/cart` ;
  - défilement du bouton hero vers la grille ;
  - fenêtre de personnalisation : ouverture, fermeture par le bouton retour, adresse `#modele-...` ;
  - refus d’un fichier non image ;
  - erreur serveur affichée sans faux succès ;
  - envoi multipart vers `/cart/add.js`, puis suppression de la ligne technique ;
  - aperçu, suppression et nouvel envoi de l’image ;
  - passage à la page modèle et ouverture automatique d’un **formulaire de commande simulé** de type Codleform, qui reçoit le lien de l’image, les instructions et la variante ;
  - commande bloquée sans image ;
  - envoi natif du formulaire bloqué (aucun POST vers `/cart/add`) ;
  - variantes : prix, identifiant et rupture de stock ;
  - balise `image-facultative` ;
  - atelier de personnalisation ;
  - `/cart` redirigé vers les modèles ;
  - aucun débordement horizontal sur mobile ;
  - menu mobile ;
  - barre de commande fixe ;
  - aucune erreur JavaScript.
- **Pas encore testé sur une vraie boutique avec Codleform installé.** La commande test de la section 5 reste donc indispensable.

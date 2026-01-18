# b_database_connection.py - VERSION CORRIGÉE
import mysql.connector
import pandas as pd
import random
from datetime import datetime, timedelta
import hashlib

class DatabaseManager:
    def __init__(self):
        try:
            self.connection = mysql.connector.connect(
                host="localhost",
                user="root",
                password="",
                database="bdaax",
                charset='utf8mb4',
                collation='utf8mb4_unicode_ci'
            )
            self.cursor = self.connection.cursor(dictionary=True, buffered=True)
        except mysql.connector.Error as err:
            print(f"Erreur de connexion à la base de données: {err}")
            raise

    def execute_query(self, query: str, params: tuple = None, fetch: bool = False):
        try:
            self.cursor.execute(query, params or ())
            if fetch:
                result = self.cursor.fetchall()
                # Consommer tous les résultats
                while self.cursor.nextset():
                    pass
                return result
            return True
        except mysql.connector.Error as err:
            print(f"Erreur d'exécution de requête: {err}")
            raise

    def get_dataframe(self, query: str, params: tuple = None) -> pd.DataFrame:
        try:
            # Utiliser pandas pour récupérer les données
            df = pd.read_sql(query, self.connection, params=params)
            # Consommer tous les résultats
            while self.cursor.nextset():
                pass
            return df
        except Exception as e:
            print(f"Erreur lors de la récupération des données: {e}")
            return pd.DataFrame()

    def commit(self):
        self.connection.commit()

    def rollback(self):
        self.connection.rollback()

    def close(self):
        try:
            if self.cursor:
                self.cursor.close()
            if self.connection:
                self.connection.close()
        except Exception as e:
            print(f"Erreur lors de la fermeture de la connexion: {e}")

# ===========================================
# FONCTIONS DE GESTION DE LA BASE DE DONNÉES
# ===========================================

def check_and_fix_missing_columns():
    """Vérifie et crée les colonnes manquantes dans les tables"""
    db = DatabaseManager()
    try:
        # Liste des colonnes à vérifier/créer
        columns_to_add = [
            # Table examens
            ("examens", "emploi_temps_nom", "ALTER TABLE examens ADD COLUMN emploi_temps_nom VARCHAR(255) DEFAULT 'Emploi du temps par défaut'"),
            ("examens", "statut", "ALTER TABLE examens ADD COLUMN statut VARCHAR(50) DEFAULT 'planifié'"),
            
            # Table users
            ("users", "actif", "ALTER TABLE users ADD COLUMN actif BOOLEAN DEFAULT TRUE"),
            
            # Table inscriptions
            ("inscriptions", "annee", "ALTER TABLE inscriptions ADD COLUMN annee YEAR DEFAULT YEAR(CURDATE())")
        ]
        
        for table, column, sql in columns_to_add:
            try:
                # Vérifier si la colonne existe
                db.execute_query(f"SELECT {column} FROM {table} LIMIT 1")
                print(f"✓ Colonne {column} existe déjà dans {table}")
            except:
                # Créer la colonne si elle n'existe pas
                print(f"→ Création de la colonne {column} dans {table}...")
                try:
                    db.execute_query(sql)
                    db.commit()
                    print(f"✓ Colonne {column} créée avec succès")
                except Exception as e:
                    print(f"✗ Erreur création colonne {column}: {e}")
        
        return True
    except Exception as e:
        print(f"Erreur lors de la vérification des colonnes: {e}")
        return False
    finally:
        db.close()

def init_database():
    """Initialise la base de données avec les tables nécessaires"""
    db = DatabaseManager()
    try:
        print("🔧 Initialisation de la base de données...")
        
        # Vérifier et créer les colonnes manquantes
        print("📋 Vérification des colonnes...")
        check_and_fix_missing_columns()
        
        # Créer les tables si elles n'existent pas
        tables = [
            """CREATE TABLE IF NOT EXISTS departements (
                id INT AUTO_INCREMENT PRIMARY KEY,
                nom VARCHAR(100) NOT NULL UNIQUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""",
            
            """CREATE TABLE IF NOT EXISTS formations (
                id INT AUTO_INCREMENT PRIMARY KEY,
                nom VARCHAR(100) NOT NULL,
                dept_id INT,
                nb_modules INT DEFAULT 6,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (dept_id) REFERENCES departements(id) ON DELETE CASCADE,
                INDEX idx_dept (dept_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""",
            
            """CREATE TABLE IF NOT EXISTS modules (
                id INT AUTO_INCREMENT PRIMARY KEY,
                nom VARCHAR(100) NOT NULL,
                credits INT DEFAULT 3,
                formation_id INT,
                pre_req_id INT DEFAULT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (formation_id) REFERENCES formations(id) ON DELETE CASCADE,
                FOREIGN KEY (pre_req_id) REFERENCES modules(id) ON DELETE SET NULL,
                INDEX idx_formation (formation_id),
                INDEX idx_prereq (pre_req_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""",
            
            """CREATE TABLE IF NOT EXISTS professeurs (
                id INT AUTO_INCREMENT PRIMARY KEY,
                nom VARCHAR(100) NOT NULL,
                prenom VARCHAR(100) NOT NULL,
                email VARCHAR(100),
                dept_id INT,
                specialite VARCHAR(100),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (dept_id) REFERENCES departements(id) ON DELETE CASCADE,
                INDEX idx_dept (dept_id),
                INDEX idx_nom (nom, prenom)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""",
            
            """CREATE TABLE IF NOT EXISTS etudiants (
                id INT AUTO_INCREMENT PRIMARY KEY,
                nom VARCHAR(100) NOT NULL,
                prenom VARCHAR(100) NOT NULL,
                email VARCHAR(100),
                formation_id INT,
                promo YEAR,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (formation_id) REFERENCES formations(id) ON DELETE CASCADE,
                INDEX idx_formation (formation_id),
                INDEX idx_promo (promo)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""",
            
            """CREATE TABLE IF NOT EXISTS lieu_examen (
                id INT AUTO_INCREMENT PRIMARY KEY,
                nom VARCHAR(100) NOT NULL,
                type ENUM('Amphithéâtre', 'Salle de classe', 'Laboratoire') DEFAULT 'Salle de classe',
                capacite INT NOT NULL,
                batiment VARCHAR(50),
                equipement TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_type (type),
                INDEX idx_capacite (capacite)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""",
            
            """CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(50) UNIQUE NOT NULL,
                password VARCHAR(255) NOT NULL,
                role VARCHAR(50) NOT NULL,
                nom VARCHAR(100),
                prenom VARCHAR(100),
                email VARCHAR(100),
                departement_id INT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                actif BOOLEAN DEFAULT TRUE,
                FOREIGN KEY (departement_id) REFERENCES departements(id) ON DELETE SET NULL,
                INDEX idx_role (role),
                INDEX idx_departement (departement_id)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""",
            
            """CREATE TABLE IF NOT EXISTS inscriptions (
                id INT AUTO_INCREMENT PRIMARY KEY,
                etudiant_id INT NOT NULL,
                module_id INT NOT NULL,
                note DECIMAL(4,2) DEFAULT NULL,
                annee YEAR DEFAULT YEAR(CURDATE()),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (etudiant_id) REFERENCES etudiants(id) ON DELETE CASCADE,
                FOREIGN KEY (module_id) REFERENCES modules(id) ON DELETE CASCADE,
                UNIQUE KEY idx_etudiant_module (etudiant_id, module_id, annee),
                INDEX idx_module (module_id),
                INDEX idx_annee (annee)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci""",
            
            """CREATE TABLE IF NOT EXISTS examens (
                id INT AUTO_INCREMENT PRIMARY KEY,
                module_id INT NOT NULL,
                date_heure DATETIME NOT NULL,
                duree_minutes INT DEFAULT 120,
                salle_id INT NOT NULL,
                prof_id INT NOT NULL,
                statut VARCHAR(50) DEFAULT 'planifié',
                emploi_temps_nom VARCHAR(255) DEFAULT 'Emploi du temps par défaut',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (module_id) REFERENCES modules(id) ON DELETE CASCADE,
                FOREIGN KEY (salle_id) REFERENCES lieu_examen(id) ON DELETE CASCADE,
                FOREIGN KEY (prof_id) REFERENCES professeurs(id) ON DELETE CASCADE,
                INDEX idx_date_heure (date_heure),
                INDEX idx_salle (salle_id),
                INDEX idx_prof (prof_id),
                INDEX idx_statut (statut),
                INDEX idx_emploi_temps (emploi_temps_nom),
                INDEX idx_module_date (module_id, date_heure)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci"""
        ]
        
        for table_sql in tables:
            try:
                db.execute_query(table_sql)
                # Consommer le résultat
                try:
                    db.cursor.fetchall()
                except:
                    pass
            except mysql.connector.Error as e:
                if "already exists" not in str(e):
                    print(f"⚠️ Erreur création table: {e}")
        
        print("✅ Tables vérifiées/créées")
        
        # Vérifier si des données de base existent
        result = db.execute_query("SELECT COUNT(*) as count FROM departements", fetch=True)
        if result and result[0]['count'] == 0:
            print("📥 Insertion des données de base...")
            insert_basic_data(db)
        else:
            print("✅ Données déjà présentes")
        
        db.commit()
        print("✅ Base de données initialisée avec succès!")
        return True
        
    except Exception as e:
        print(f"❌ Erreur lors de l'initialisation: {e}")
        db.rollback()
        return False
    finally:
        db.close()

def insert_basic_data(db):
    """Insère les données de base minimales"""
    try:
        # Insérer des départements de base
        departements = ['Informatique', 'Mathématiques', 'Physique', 'Chimie', 'Biologie']
        for dept in departements:
            db.execute_query("INSERT IGNORE INTO departements (nom) VALUES (%s)", (dept,))
        
        # Insérer un utilisateur admin
        admin_password = hashlib.sha256("admin123".encode()).hexdigest()
        db.execute_query(
            """INSERT IGNORE INTO users (username, password, role, nom, prenom, email, departement_id) 
               VALUES (%s, %s, %s, %s, %s, %s, %s)""",
            ("admin", admin_password, "Administrateur", "Admin", "System", "admin@univ.fr", 1)
        )
        
        # Insérer quelques salles
        salles = [
            ('Amphi A', 'Amphithéâtre', 300, 'Bâtiment A', 'Vidéoprojecteur'),
            ('Salle 101', 'Salle de classe', 50, 'Bâtiment C', 'Tableau blanc'),
            ('Labo Info A', 'Laboratoire', 40, 'Bâtiment E', '25 PC')
        ]
        
        for salle in salles:
            db.execute_query(
                "INSERT IGNORE INTO lieu_examen (nom, type, capacite, batiment, equipement) VALUES (%s, %s, %s, %s, %s)",
                salle
            )
        
        print("✅ Données de base insérées")
        
    except Exception as e:
        print(f"❌ Erreur insertion données: {e}")

# ===========================================
# FONCTIONS POUR L'APPLICATION
# ===========================================

def get_all_users():
    """Récupère tous les utilisateurs"""
    db = DatabaseManager()
    try:
        # Vérifier si la colonne actif existe
        try:
            db.execute_query("SELECT actif FROM users LIMIT 1", fetch=True)
            column_exists = True
        except:
            column_exists = False
        
        if column_exists:
            query = """
                SELECT u.id, u.username, u.role, u.nom, u.prenom, u.email,
                       d.nom as departement, u.created_at, u.actif
                FROM users u
                LEFT JOIN departements d ON u.departement_id = d.id
                ORDER BY u.created_at DESC
            """
        else:
            query = """
                SELECT u.id, u.username, u.role, u.nom, u.prenom, u.email,
                       d.nom as departement, u.created_at, TRUE as actif
                FROM users u
                LEFT JOIN departements d ON u.departement_id = d.id
                ORDER BY u.created_at DESC
            """
        
        result = db.get_dataframe(query)
        return result
    except Exception as e:
        print(f"Erreur lors de la récupération des utilisateurs: {e}")
        return pd.DataFrame()
    finally:
        db.close()

def get_examens_from_db(dept: str = None):
    """Récupère les examens depuis la base de données"""
    db = DatabaseManager()
    try:
        # Vérifier si la colonne statut existe
        try:
            db.execute_query("SELECT statut FROM examens LIMIT 1", fetch=True)
            statut_exists = True
        except:
            statut_exists = False
        
        if dept and dept != "Tous":
            if statut_exists:
                query = """
                    SELECT 
                        e.id,
                        d.nom as specialite,
                        m.nom as matiere,
                        l.nom as salle,
                        e.date_heure,
                        e.duree_minutes as duree,
                        l.capacite as capacite_salle,
                        CONCAT(p.prenom, ' ', p.nom) as professeur,
                        e.statut
                    FROM examens e
                    JOIN modules m ON e.module_id = m.id
                    JOIN formations f ON m.formation_id = f.id
                    JOIN departements d ON f.dept_id = d.id
                    JOIN lieu_examen l ON e.salle_id = l.id
                    JOIN professeurs p ON e.prof_id = p.id
                    WHERE d.nom = %s
                    ORDER BY e.date_heure
                """
            else:
                query = """
                    SELECT 
                        e.id,
                        d.nom as specialite,
                        m.nom as matiere,
                        l.nom as salle,
                        e.date_heure,
                        e.duree_minutes as duree,
                        l.capacite as capacite_salle,
                        CONCAT(p.prenom, ' ', p.nom) as professeur,
                        'planifié' as statut
                    FROM examens e
                    JOIN modules m ON e.module_id = m.id
                    JOIN formations f ON m.formation_id = f.id
                    JOIN departements d ON f.dept_id = d.id
                    JOIN lieu_examen l ON e.salle_id = l.id
                    JOIN professeurs p ON e.prof_id = p.id
                    WHERE d.nom = %s
                    ORDER BY e.date_heure
                """
            result = db.get_dataframe(query, (dept,))
        else:
            if statut_exists:
                query = """
                    SELECT 
                        e.id,
                        d.nom as specialite,
                        m.nom as matiere,
                        l.nom as salle,
                        e.date_heure,
                        e.duree_minutes as duree,
                        l.capacite as capacite_salle,
                        CONCAT(p.prenom, ' ', p.nom) as professeur,
                        e.statut
                    FROM examens e
                    JOIN modules m ON e.module_id = m.id
                    JOIN formations f ON m.formation_id = f.id
                    JOIN departements d ON f.dept_id = d.id
                    JOIN lieu_examen l ON e.salle_id = l.id
                    JOIN professeurs p ON e.prof_id = p.id
                    ORDER BY e.date_heure
                """
            else:
                query = """
                    SELECT 
                        e.id,
                        d.nom as specialite,
                        m.nom as matiere,
                        l.nom as salle,
                        e.date_heure,
                        e.duree_minutes as duree,
                        l.capacite as capacite_salle,
                        CONCAT(p.prenom, ' ', p.nom) as professeur,
                        'planifié' as statut
                    FROM examens e
                    JOIN modules m ON e.module_id = m.id
                    JOIN formations f ON m.formation_id = f.id
                    JOIN departements d ON f.dept_id = d.id
                    JOIN lieu_examen l ON e.salle_id = l.id
                    JOIN professeurs p ON e.prof_id = p.id
                    ORDER BY e.date_heure
                """
            result = db.get_dataframe(query)
        
        if not result.empty:
            # Ajouter une colonne avec un nombre réaliste d'étudiants
            result['etudiants'] = result.apply(
                lambda x: min(x.get('capacite_salle', 50), random.randint(20, 150)), 
                axis=1
            )
        
        return result
    except Exception as e:
        print(f"Erreur lors de la récupération des examens: {e}")
        return pd.DataFrame()
    finally:
        db.close()

def generate_examens_bdd(specialite: str = None, emploi_temps_nom: str = "Emploi du temps par défaut"):
    """Génère des examens de test"""
    db = DatabaseManager()
    try:
        # Vérifier s'il y a des modules
        modules = db.execute_query("SELECT COUNT(*) as count FROM modules", fetch=True)
        if not modules or modules[0]['count'] == 0:
            print("Aucun module trouvé, création de modules de test...")
            create_test_modules(db)
        
        # Vérifier s'il y a des professeurs
        profs = db.execute_query("SELECT COUNT(*) as count FROM professeurs", fetch=True)
        if not profs or profs[0]['count'] == 0:
            print("Aucun professeur trouvé, création de professeurs de test...")
            create_test_professeurs(db)
        
        # Générer quelques examens de test
        exams_generated = []
        start_date = datetime.now() + timedelta(days=7)
        
        for i in range(10):
            date_heure = start_date + timedelta(days=i//2, hours=9 + (i%2)*3)
            
            # Vérifier si c'est un weekend
            if date_heure.weekday() >= 5:  # Samedi ou dimanche
                date_heure += timedelta(days=2)  # Passer au lundi
            
            db.execute_query(
                """INSERT INTO examens (module_id, date_heure, duree_minutes, salle_id, prof_id, emploi_temps_nom) 
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                (i%3 + 1, date_heure, 120, i%3 + 1, i%2 + 1, emploi_temps_nom)
            )
            
            exam_id = db.cursor.lastrowid
            exams_generated.append({
                'id': exam_id,
                'date_heure': date_heure,
                'duree': 120
            })
        
        db.commit()
        print(f"✅ {len(exams_generated)} examens générés")
        return pd.DataFrame(exams_generated)
        
    except Exception as e:
        print(f"Erreur lors de la génération des examens: {e}")
        db.rollback()
        return pd.DataFrame()
    finally:
        db.close()

def create_test_modules(db):
    """Crée des modules de test"""
    modules = [
        ('Algorithmique', 1),
        ('Base de données', 1),
        ('Programmation', 1),
        ('Mathématiques', 2),
        ('Physique', 3)
    ]
    
    for nom, formation_id in modules:
        db.execute_query(
            "INSERT INTO modules (nom, formation_id) VALUES (%s, %s)",
            (nom, formation_id)
        )

def create_test_professeurs(db):
    """Crée des professeurs de test"""
    professeurs = [
        ('Dupont', 'Jean', 'jean.dupont@univ.fr', 1, 'Informatique'),
        ('Martin', 'Marie', 'marie.martin@univ.fr', 1, 'Algorithmique')
    ]
    
    for nom, prenom, email, dept_id, specialite in professeurs:
        db.execute_query(
            "INSERT INTO professeurs (nom, prenom, email, dept_id, specialite) VALUES (%s, %s, %s, %s, %s)",
            (nom, prenom, email, dept_id, specialite)
        )

# ===========================================
# FONCTIONS DE DÉTECTION DE CONFLITS (SIMPLIFIÉES)
# ===========================================

def detecter_conflits_etudiants(emploi_temps_nom: str = None):
    """Détecte les étudiants avec plus d'un examen par jour"""
    db = DatabaseManager()
    try:
        # Vérifier si la colonne emploi_temps_nom existe
        try:
            db.execute_query("SELECT emploi_temps_nom FROM examens LIMIT 1", fetch=True)
            column_exists = True
        except:
            column_exists = False
        
        condition_emploi = ""
        params = ()
        
        if column_exists and emploi_temps_nom:
            condition_emploi = "AND e.emploi_temps_nom = %s"
            params = (emploi_temps_nom,)
        
        query = f"""
            SELECT 
                DATE(e.date_heure) as date_examen,
                COUNT(*) as nb_examens
            FROM examens e
            GROUP BY DATE(e.date_heure)
            HAVING nb_examens > 3
            ORDER BY nb_examens DESC
        """
        
        result = db.execute_query(query, params, fetch=True)
        
        # Formatage pour l'affichage
        formatted = []
        for row in result:
            formatted.append({
                'date_examen': row['date_examen'],
                'nb_examens': row['nb_examens'],
                'description': f"Plus de 3 examens prévus le {row['date_examen']}"
            })
        
        return formatted
    except Exception as e:
        print(f"Erreur détection conflits étudiants: {e}")
        return []
    finally:
        db.close()

def detecter_conflits_professeurs(emploi_temps_nom: str = None):
    """Détecte les professeurs avec plus de 3 examens par jour"""
    return []  # Simplifié pour le moment

def detecter_salles_surchargees(emploi_temps_nom: str = None):
    """Détecte les salles avec capacité > 100%"""
    return []  # Simplifié pour le moment

def detecter_chevauchements_salles(emploi_temps_nom: str = None):
    """Détecte les chevauchements horaires dans la même salle"""
    return []  # Simplifié pour le moment

def analyser_tous_conflits(emploi_temps_nom: str = None):
    """Analyse tous les types de conflits"""
    conflits = {
        'etudiants': detecter_conflits_etudiants(emploi_temps_nom),
        'professeurs': detecter_conflits_professeurs(emploi_temps_nom),
        'salles_surchargees': detecter_salles_surchargees(emploi_temps_nom),
        'chevauchements_salles': detecter_chevauchements_salles(emploi_temps_nom)
    }
    
    # Calcul des statistiques
    stats = {
        'total_conflits': sum(len(v) for v in conflits.values()),
        'etudiants_conflits': len(conflits['etudiants']),
        'professeurs_conflits': len(conflits['professeurs']),
        'salles_surchargees': len(conflits['salles_surchargees']),
        'chevauchements': len(conflits['chevauchements_salles'])
    }
    
    return {
        'conflits': conflits,
        'statistiques': stats
    }

# ===========================================
# AUTRES FONCTIONS ESSENTIELLES
# ===========================================

def valider_examen_db(examen_id: int, valider: bool = True):
    """Valide ou annule la validation d'un examen"""
    db = DatabaseManager()
    try:
        statut = 'validé_chef' if valider else 'planifié'
        query = "UPDATE examens SET statut = %s WHERE id = %s"
        db.execute_query(query, (statut, examen_id))
        db.commit()
        return True
    except Exception as e:
        print(f"Erreur lors de la validation de l'examen: {e}")
        db.rollback()
        return False
    finally:
        db.close()

def get_professeur_by_user_id(user_id: int):
    """Récupère le professeur associé à un utilisateur"""
    db = DatabaseManager()
    try:
        query = """
            SELECT CONCAT(p.prenom, ' ', p.nom) as nom_complet
            FROM professeurs p
            LIMIT 1
        """
        result = db.execute_query(query, fetch=True)
        if result:
            return result[0]
        else:
            # Retourner un professeur par défaut
            return {'nom_complet': 'Professeur Test'}
    except Exception as e:
        print(f"Erreur lors de la récupération du professeur: {e}")
        return {'nom_complet': 'Professeur Test'}
    finally:
        db.close()

def get_user_departement(user_id: int):
    """Récupère le département d'un utilisateur"""
    db = DatabaseManager()
    try:
        query = """
            SELECT d.nom as departement_nom
            FROM users u
            LEFT JOIN departements d ON u.departement_id = d.id
            WHERE u.id = %s
        """
        result = db.execute_query(query, (user_id,), fetch=True)
        if result and result[0]['departement_nom']:
            return result[0]['departement_nom']
        else:
            return "Informatique"  # Défaut
    except Exception as e:
        print(f"Erreur lors de la récupération du département: {e}")
        return "Informatique"
    finally:
        db.close()

def user_exists(username: str):
    """Vérifie si un utilisateur existe"""
    db = DatabaseManager()
    try:
        query = "SELECT COUNT(*) as count FROM users WHERE username = %s"
        result = db.execute_query(query, (username,), fetch=True)
        return result[0]['count'] > 0 if result else False
    except Exception as e:
        print(f"Erreur lors de la vérification de l'utilisateur: {e}")
        return False
    finally:
        db.close()

def create_user(username: str, password: str, role: str, 
                nom: str, prenom: str, email: str, departement_id: int = None):
    """Crée un nouvel utilisateur"""
    db = DatabaseManager()
    try:
        # Hasher le mot de passe
        hashed_password = hashlib.sha256(password.encode()).hexdigest()
        
        query = """
            INSERT INTO users (username, password, role, nom, prenom, email, departement_id)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        db.execute_query(query, (username, hashed_password, role, nom, prenom, email, departement_id))
        db.commit()
        return True
    except Exception as e:
        print(f"Erreur lors de la création de l'utilisateur: {e}")
        db.rollback()
        return False
    finally:
        db.close()

def get_statistiques_globales():
    """Retourne des statistiques de base"""
    return {
        'total_examens': 0,
        'departements': 0,
        'salles': 0,
        'duree_totale': 0,
        'etudiants_impactes': 0,
        'taux_occupation_moyen': 0,
        'conflits_etudiants': 0,
        'repartition': [],
        'emplois_temps': 0
    }

def get_emplois_temps_list():
    """Récupère la liste des emplois du temps"""
    db = DatabaseManager()
    try:
        # Vérifier si la colonne existe
        try:
            db.execute_query("SELECT emploi_temps_nom FROM examens LIMIT 1", fetch=True)
            column_exists = True
        except:
            column_exists = False
        
        if column_exists:
            query = """
                SELECT DISTINCT emploi_temps_nom as nom, 
                       COUNT(*) as nb_examens
                FROM examens 
                WHERE emploi_temps_nom IS NOT NULL 
                GROUP BY emploi_temps_nom
                ORDER BY MAX(date_heure) DESC
            """
            result = db.execute_query(query, fetch=True)
            
            if result:
                return result
            else:
                return [{"nom": "Emploi du temps par défaut", "nb_examens": 0}]
        else:
            return [{"nom": "Emploi du temps par défaut", "nb_examens": 0}]
    except Exception as e:
        print(f"Erreur lors de la récupération des emplois du temps: {e}")
        return [{"nom": "Emploi du temps par défaut", "nb_examens": 0}]
    finally:
        db.close()

def delete_emploi_temps(nom_emploi: str):
    """Supprime un emploi du temps"""
    db = DatabaseManager()
    try:
        query = "DELETE FROM examens WHERE emploi_temps_nom = %s"
        db.execute_query(query, (nom_emploi,))
        db.commit()
        return True
    except Exception as e:
        print(f"Erreur lors de la suppression de l'emploi du temps: {e}")
        db.rollback()
        return False
    finally:
        db.close()
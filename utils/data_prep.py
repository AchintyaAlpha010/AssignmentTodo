# This script is for LOCAL USE ONLY to create the habits.db file.
import sqlite3
from datetime import datetime, timedelta
import random
import os

def init_database():
    """Initializes the SQLite database, creating it from scratch."""
    
    if not os.path.exists('data'):
        os.makedirs('data')

    db_path = 'data/habits.db'
    conn = sqlite3.connect(db_path)
    
    
    conn.execute('DROP TABLE IF EXISTS logs')
    conn.execute('DROP TABLE IF EXISTS habits')
    conn.execute('DROP TABLE IF EXISTS users')
    

    conn.execute('CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT NOT NULL)')
    conn.execute('''
        CREATE TABLE habits (
            id INTEGER PRIMARY KEY, user_id INTEGER, habit_name TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )''')
    conn.execute('''
        CREATE TABLE logs (
            id INTEGER PRIMARY KEY, user_id INTEGER, habit_id INTEGER,
            date DATE NOT NULL, time_of_day TEXT NOT NULL, completed INTEGER NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (habit_id) REFERENCES habits (id)
        )''')
    
    seed_database(conn)
    
    conn.commit()
    conn.close()
    print(f"Database '{db_path}' has been created and seeded successfully.")

def seed_database(conn):
    """Fills the database with synthetic sample data."""
    users = [(i, f'User{i}') for i in range(1, 21)]
    conn.executemany('INSERT INTO users (id, name) VALUES (?, ?)', users)
    
    habit_names = ['drink water', 'stretch', 'walk', 'read', 'meditate', 'exercise', 'journal']
    habits = []
    habit_id_counter = 1
    for user_id in range(1, 21):
        for habit_name in habit_names:
            habits.append((habit_id_counter, user_id, habit_name))
            habit_id_counter += 1
    conn.executemany('INSERT INTO habits (id, user_id, habit_name) VALUES (?, ?, ?)', habits)
    
    logs = []
    times_of_day = ['morning', 'afternoon', 'night']
    start_date = datetime.now() - timedelta(days=30)
    
    for user_id in range(1, 21):
        
        cur = conn.cursor()
        user_habits = [row[0] for row in cur.execute("SELECT id FROM habits WHERE user_id = ?", (user_id,)).fetchall()]
        
        for day in range(30):
            current_date = start_date + timedelta(days=day)
            for habit_id in user_habits:
                base_prob = 0.7 + random.uniform(-0.2, 0.2)
                if current_date.weekday() >= 5: base_prob *= 0.9
                completed = 1 if random.random() < base_prob else 0
                time_of_day = random.choice(times_of_day)
                logs.append((user_id, habit_id, current_date.date(), time_of_day, completed))
    
    conn.executemany('INSERT INTO logs (user_id, habit_id, date, time_of_day, completed) VALUES (?, ?, ?, ?, ?)', logs)


if __name__ == '__main__':
    init_database()


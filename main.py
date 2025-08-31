import os
import sys
import sqlite3
import json
import pandas as pd
import io
from flask import Flask, render_template, request, redirect, url_for, flash, Response
from datetime import date


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from models.predictor import HabitPredictor
from utils.data_prep import init_database

app = Flask(__name__)
app.secret_key = os.urandom(24)

predictor = HabitPredictor()

def get_db_connection():
    """Establishes a connection to the SQLite database file."""
    conn = sqlite3.connect('data/habits.db')
    
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/')
def index():
    user_id = 1
    predictions = []
    try:
        conn = get_db_connection()
        habits = conn.execute("SELECT id, habit_name FROM habits WHERE user_id = ?", (user_id,)).fetchall()
        conn.close()

        for habit in habits:
            
            risk_scores = {
                time: predictor.predict_skip_probability(user_id, habit['id'], time)
                for time in ['morning', 'afternoon', 'night']
            }
            
            max_risk_time = max(risk_scores, key=risk_scores.get)
            max_risk_score = risk_scores[max_risk_time]

            if max_risk_score > 0.7:
                message = f"High risk! Prioritize this habit, especially in the {max_risk_time}."
            elif max_risk_score > 0.4:
                message = f"Medium risk. A little effort can keep the streak going. Watch out around {max_risk_time}."
            else:
                message = "Low risk. You're doing great with this one!"
            
            predictions.append({
                "habit_name": habit['habit_name'],
                "risk_score": max_risk_score,
                "nudge_message": message
            })
        
        
        predictions.sort(key=lambda p: p['risk_score'], reverse=True)

    except Exception as e:
        flash(f"Error reading database or making predictions: {e}. Did you run the database setup script?")
        predictions = []

    return render_template('index.html', predictions=predictions)


@app.route('/log', methods=('GET', 'POST'))
def log():
    user_id = 1
    conn = get_db_connection()
    
    if request.method == 'POST':
        habit_id = request.form['habit_id']
        time_of_day = request.form['time_of_day']
        completed = request.form['completed']
        log_date = date.today()
        
        
        existing_log = conn.execute(
            'SELECT id FROM logs WHERE user_id = ? AND habit_id = ? AND date = ?',
            (user_id, habit_id, log_date)
        ).fetchone()
        
        if existing_log:
            
            conn.execute(
                'UPDATE logs SET time_of_day = ?, completed = ? WHERE id = ?',
                (time_of_day, completed, existing_log['id'])
            )
        else:
            
            conn.execute(
                'INSERT INTO logs (user_id, habit_id, date, time_of_day, completed) VALUES (?, ?, ?, ?, ?)',
                (user_id, habit_id, log_date, time_of_day, completed)
            )
        conn.commit()
        conn.close()
        flash("Habit logged successfully!")
        return redirect(url_for('index'))

    
    habits = conn.execute("SELECT id, habit_name FROM habits WHERE user_id = ?", (user_id,)).fetchall()
    conn.close()
    
    return render_template('log.html', habits=habits)


@app.route('/add_habit', methods=('GET', 'POST'))
def add_habit():
    user_id = 1
    if request.method == 'POST':
        habit_name = request.form['habit_name'].lower().strip() 
        if not habit_name:
            flash("Habit name cannot be empty.")
            return redirect(url_for('add_habit'))
        
        conn = get_db_connection()
        
        existing_habit = conn.execute('SELECT id FROM habits WHERE user_id = ? AND habit_name = ?', (user_id, habit_name)).fetchone()
        if existing_habit:
            flash(f"'{habit_name}' already exists.")
        else:
            conn.execute('INSERT INTO habits (user_id, habit_name) VALUES (?, ?)', (user_id, habit_name))
            conn.commit()
            flash(f"'{habit_name}' has been added.")
        conn.close()
        return redirect(url_for('index'))
        
    return render_template('add_habit.html')


@app.route('/history')
def history():
    user_id = 1
    conn = get_db_connection()

    weekly_completion_query = """
        SELECT 
            strftime('%Y-%W', date) as week,
            (SUM(completed) * 100.0 / COUNT(id)) as completed
        FROM logs
        WHERE user_id = ?
        GROUP BY week
        ORDER BY week
        LIMIT 10;
    """
    completion_rates = [dict(row) for row in conn.execute(weekly_completion_query, (user_id,)).fetchall()]
    

    daily_incompletion_query = """
        SELECT
            date,
            (1.0 - (SUM(completed) * 1.0 / COUNT(id))) * 100.0 as risk
        FROM logs
        WHERE user_id = ?
        GROUP BY date
        ORDER BY date DESC
        LIMIT 30;
    """
    risk_trends = [dict(row) for row in conn.execute(daily_incompletion_query, (user_id,)).fetchall()]
    risk_trends.reverse() 

    time_completion_query = """
        SELECT
            time_of_day,
            (SUM(completed) * 100.0 / COUNT(id)) as completion_rate
        FROM logs
        WHERE user_id = ?
        GROUP BY time_of_day
        ORDER BY time_of_day;
    """
    time_completion = [dict(row) for row in conn.execute(time_completion_query, (user_id,)).fetchall()]
    
    
    history_data = conn.execute("""
        SELECT h.habit_name, l.date, l.time_of_day, l.completed 
        FROM logs l JOIN habits h ON l.habit_id = h.id
        WHERE l.user_id = ?
        ORDER BY l.date DESC, h.habit_name
        LIMIT 10
    """, (user_id,)).fetchall()

    conn.close()

    return render_template(
        'history.html',
        history_data=history_data,
        completion_rates=json.dumps(completion_rates),
        risk_trends=json.dumps(risk_trends),
        time_completion=json.dumps(time_completion)
    )

@app.route('/export')
def export():
    user_id = 1
    conn = get_db_connection()
    
    query = """
        SELECT 
            l.date,
            h.habit_name,
            l.time_of_day,
            CASE WHEN l.completed = 1 THEN 'Yes' ELSE 'No' END as completed
        FROM logs l JOIN habits h ON l.habit_id = h.id
        WHERE l.user_id = ?
        ORDER BY l.date;
    """
    df = pd.read_sql_query(query, conn, params=(user_id,))
    conn.close()
    
   
    csv_buffer = io.StringIO()
    df.to_csv(csv_buffer, index=False)
    
    
    response = Response(
        csv_buffer.getvalue(),
        mimetype="text/csv",
        headers={"Content-disposition": "attachment; filename=habit_history.csv"}
    )
    return response


@app.route('/train')
def train_model():
    try:
        flash("Training should be done from the command line. Run 'python train_local.py' in your terminal.")
    except Exception as e:
        flash(f"An error occurred: {e}")
    return redirect(url_for('index'))


if __name__ == '__main__':
  
    if not os.path.exists('data'):
        os.makedirs('data')
    
    if not os.path.exists('data/habits.db'):
        init_database()
        
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port, debug=True)
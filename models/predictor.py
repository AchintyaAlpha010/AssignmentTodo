import tensorflow as tf
from tensorflow.keras.models import Model
from tensorflow.keras.layers import Input, LSTM, Dense, Concatenate
import numpy as np
import pandas as pd
import sqlite3
import os
from datetime import date, timedelta

class HabitPredictor:
    def __init__(self):
        self.model = None
        self.is_trained = False
        
       
        model_path = os.path.join(os.path.dirname(__file__), 'habit_model.h5')
        if os.path.exists(model_path):
            self.load_model(model_path)

    def get_db_connection(self):
        """Helper to connect to the SQLite database."""
        db_path = os.path.join(os.path.dirname(__file__), '..', 'data', 'habits.db')
        conn = sqlite3.connect(db_path)
        return conn

    def load_model(self, model_path):
        """Loads the pre-trained Keras model from a file."""
        try:
            self.model = tf.keras.models.load_model(model_path)
            self.is_trained = True
            print("Model loaded successfully from models/habit_model.h5")
        except Exception as e:
            self.model = None
            self.is_trained = False
            print(f"Could not load existing model from {model_path}: {e}")
            print("Predictions will return a default value of 0.5.")

    def predict_skip_probability(self, user_id, habit_id, time_of_day):
        """Predicts skip probability for a given habit and time of day."""
        if not self.is_trained or self.model is None:
            
            return 0.5 

        features = self._prepare_prediction_features(user_id, habit_id, time_of_day)
        if features is None:
            return 0.5 
        
    
        try:
            prediction = self.model.predict([
                features['habit'].reshape(1, -1),
                features['time'].reshape(1, -1),
                features['streak'].reshape(1, -1),
                features['sequence'].reshape(1, 7, 1)
            ], verbose=0) 
            return float(prediction[0][0])
        except Exception as e:
            print(f"Error during model prediction: {e}")
            return 0.5


  
    def _prepare_prediction_features(self, user_id, habit_id, time_of_day):
        """Prepares a single feature set for prediction."""
        conn = self.get_db_connection()
        habit = conn.execute('SELECT habit_name FROM habits WHERE id = ?', (habit_id,)).fetchone()
        
        if not habit:
            conn.close()
            return None
        
        
        today = date.today()
        seven_days_ago = today - timedelta(days=7)
        
        logs_df = pd.read_sql_query("""
            SELECT completed FROM logs
            WHERE user_id = ? AND habit_id = ? AND date BETWEEN ? AND ?
            ORDER BY date ASC
        """, conn, params=(user_id, habit_id, seven_days_ago.isoformat(), (today - timedelta(days=1)).isoformat()))
        
        conn.close()

        
        sequence = logs_df['completed'].values.tolist()
        while len(sequence) < 7:
            sequence.insert(0, 0) 
        
        sequence = np.array(sequence[-7:]) 
        
        streak = self._calculate_streak(sequence) 
        
        return {
            'habit': np.array(self._encode_habit(habit[0])),
            
            'time': np.array(self._encode_time(time_of_day)),
            'streak': np.array([streak]),
            'sequence': sequence.reshape(-1, 1)
        }
        
    def _encode_habit(self, habit_name):
        
        habits = ['drink water', 'stretch', 'walk', 'read', 'meditate', 'exercise', 'journal']
        encoded = [0] * len(habits)
        if habit_name in habits:
            encoded[habits.index(habit_name)] = 1
        return encoded

    def _encode_time(self, time_of_day):
        times = ['morning', 'afternoon', 'night']
        return [1 if t == time_of_day else 0 for t in times]

    def _calculate_streak(self, completion_history):
        """Calculates the current streak from a list of completion statuses (0 or 1)."""
        if len(completion_history) == 0: return 0
        streak = 0
        for completed in reversed(completion_history):
            if completed == 1: streak += 1
            else: break
        return streak
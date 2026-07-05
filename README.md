# Football Simulation Application

A comprehensive football match simulation application designed for local Afghan coaches, featuring advanced tactical analysis, player performance tracking, and optimization algorithms.

## 🚀 Features

### Core Features
- **Player Management**: Detailed player attributes (physical, technical, mental, advanced)
- **Tactical Settings**: Comprehensive tactical parameters (pressing, defensive line, attacking width, etc.)
- **Match Preparation**: Training regimes and duration settings
- **Match Simulation**: Realistic possession-based simulation with detailed statistics

### Advanced Features
- **Genetic Algorithm Optimization**: Automatic lineup optimization
- **Particle Swarm Optimization**: Tactical settings optimization
- **Advanced Reporting System**: Professional match analysis with charts and visualizations
- **Player Performance Tracking**: Individual player statistics and ratings
- **Tactical Analysis**: Detailed breakdown of tactical effectiveness
- **Coaching Recommendations**: Actionable advice based on match analysis

### Reporting System
- 📊 **Visual Charts**: Possession, shots, conversion rates, fouls
- 🎯 **Player Performance**: Individual ratings, goals, assists, key passes
- ⚽ **Tactical Analysis**: Formation effectiveness, tactical parameters
- 📈 **Statistics Comparison**: Side-by-side team performance analysis
- 💡 **Coaching Recommendations**: Actionable improvement suggestions
- 🕐 **Key Moments Timeline**: Important match events

## 📋 Requirements

### System Requirements
- **Python**: 3.7 or higher
- **Operating System**: Windows, macOS, or Linux
- **Memory**: 512MB RAM minimum
- **Storage**: 100MB free space

### Python Libraries
- `numpy` >= 1.21.0
- `matplotlib` >= 3.5.0
- `tkinter` (built-in with Python)

## 🛠️ Installation

### Method 1: Automatic Installation (Recommended)

1. **Clone or download** the application files
2. **Run the installation script**:
   ```bash
   python install_libraries.py
   ```
3. **Start the application**:
   ```bash
   python app.py
   ```

### Method 2: Manual Installation

1. **Install Python 3.7+** if not already installed
2. **Install pip** (if not available):
   ```bash
   python -m ensurepip --upgrade
   ```
3. **Install required libraries**:
   ```bash
   pip install -r requirements.txt
   ```
   Or install individually:
   ```bash
   pip install numpy matplotlib
   ```
4. **Start the application**:
   ```bash
   python app.py
   ```

### Method 3: Using Conda (if you have Anaconda)

```bash
conda install numpy matplotlib
python app.py
```

## 🎮 How to Use

### 1. Team Setup
- **Enter Team 1**: Add players with detailed attributes
- **Enter Team 2**: Add players or use dummy opponents
- **Set Tactical Settings**: Configure pressing, defensive line, attacking width, etc.
- **Set Match Preparation**: Choose training regime and duration

### 2. Match Simulation
- **Run Basic Simulation**: See immediate results
- **Optimize Lineup**: Use Genetic Algorithm to find best 11 players
- **Optimize Tactics**: Use Particle Swarm Optimization for tactical settings
- **Compare Results**: See before/after optimization comparison

### 3. Analysis
- **View Comprehensive Reports**: Detailed match analysis
- **Analyze Player Performance**: Individual player statistics
- **Review Tactical Effectiveness**: How well tactics worked
- **Get Coaching Recommendations**: Actionable improvement advice

## 📁 File Structure

```
football-simulation/
├── app.py                 # Main application file
├── ga_optimizer.py        # Genetic Algorithm optimizer
├── pso_optimizer.py       # Particle Swarm Optimization
├── requirements.txt       # Python dependencies
├── install_libraries.py   # Installation helper script
├── README.md             # This file
└── team_data/            # Saved team data
    ├── team1.json
    ├── team2.json
    └── ...
```

## 🔧 Troubleshooting

### Common Issues

1. **"No module named 'numpy'"**
   - Solution: Install numpy: `pip install numpy`

2. **"No module named 'matplotlib'"**
   - Solution: Install matplotlib: `pip install matplotlib`

3. **"No module named 'pip'"**
   - Solution: Install pip: `python -m ensurepip --upgrade`

4. **Charts not displaying**
   - The application will show text-based statistics if matplotlib is not available
   - Install matplotlib for visual charts: `pip install matplotlib`

### Getting Help

If you encounter issues:
1. Check that Python 3.7+ is installed
2. Ensure all required libraries are installed
3. Run the installation script: `python install_libraries.py`
4. Check the console for error messages

## 🎯 Target Users

This application is specifically designed for:
- **Local Afghan Coaches**: Easy-to-use interface in Persian
- **Football Teams**: Comprehensive player and tactical management
- **Coaching Education**: Learning tool for tactical understanding
- **Match Analysis**: Professional-level reporting and insights

## 🚀 Future Enhancements

Planned features for future versions:
- **Long-term Performance Tracking**: Season-long player development
- **Set-piece Strategies**: Corner kicks, free kicks, penalties
- **Match Context**: Home/away, competition type, weather
- **Export Reports**: PDF/Excel export functionality
- **Multi-language Support**: Additional languages beyond Persian

## 📞 Support

For technical support or feature requests, please contact the development team.

---

**Version**: 2.0  
**Last Updated**: 2024  
**License**: Educational Use 
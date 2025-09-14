# 🌊 ARGO AI System - Phase 1 Enhanced

An AI-powered conversational interface for ARGO ocean data discovery and visualization, specifically designed for Indian Ocean ARGO float data analysis.

## 🚀 Features

### 🤖 **AI-Powered Chat Interface**
- **ARGO Ocean Bot**: Expert chatbot for oceanographic data analysis
- **Natural Language Queries**: Ask questions in plain English
- **Scientific Insights**: Get oceanographic context and explanations
- **No API Keys Required**: Works out of the box with built-in knowledge

### 📊 **Real ARGO Data Integration**
- **Official ARGO Repositories**: Connect to ftp.ifremer.fr and INCOIS
- **Indian Ocean Focus**: Specialized for Indian Ocean ARGO data
- **Real-time Processing**: NetCDF to PostgreSQL + Vector DB
- **Multiple Data Sources**: ARGO Global, Indian ARGO Project, INCOIS

### 🗺️ **Interactive Visualizations**
- **Geospatial Explorer**: Interactive maps with multiple ARGO float locations
- **BGC Comparisons**: Bio-geo-chemical parameter analysis
- **Advanced Analytics**: Temperature, salinity, depth profiles
- **Real-time Charts**: Plotly-powered interactive visualizations

### 🎯 **Multiple Dashboard Versions**
- **Phase 1 Enhanced**: Latest version with AI chatbot
- **Simple AI Main**: Stable version with core features
- **Complete Dashboard**: Full-featured version
- **Working Dashboard**: Basic functional version

## 🏃‍♂️ Quick Start

### 1. **Clone the Repository**
```bash
git clone <your-repo-url>
cd argo-ai-system
```

### 2. **Set Up Environment**
```bash
# Create virtual environment
python -m venv argo_env
source argo_env/bin/activate  # On Windows: argo_env\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 3. **Configure Environment**
```bash
# Copy example config
cp config.env.example config.env

# Edit config.env with your settings (optional)
# Database, API keys, etc.
```

### 4. **Run the Dashboard**
```bash
# Phase 1 Enhanced (Recommended)
streamlit run src/dashboard/phase1_enhanced_dashboard.py --server.port 8503

# Or try other versions
streamlit run src/dashboard/simple_ai_main.py --server.port 8502
streamlit run src/dashboard/complete_argo_dashboard.py --server.port 8501
```

### 5. **Access the System**
- **Phase 1 Enhanced**: http://localhost:8503
- **Simple AI**: http://localhost:8502
- **Complete**: http://localhost:8501

## 📚 Documentation

- **[Quick Start Guide](QUICK_START_GUIDE.md)** - Get up and running quickly
- **[System Overview](SYSTEM_OVERVIEW.md)** - Technical architecture details
- **[Complete Solution Guide](COMPLETE_SOLUTION_GUIDE.md)** - Comprehensive implementation guide
- **[GPT Setup Guide](GPT_SETUP_GUIDE.md)** - Configure external AI providers

## 🏗️ Architecture

### **Frontend**
- **Streamlit Dashboards**: Interactive web interfaces
- **Multiple Versions**: Different feature sets and complexity levels
- **Responsive Design**: Works on desktop and mobile

### **Backend**
- **Python 3.13**: Modern Python with type hints
- **SQLAlchemy**: Database ORM and management
- **Pandas/NumPy**: Data processing and analysis
- **Plotly**: Interactive visualizations

### **Database**
- **PostgreSQL**: Relational data storage
- **Vector DB**: FAISS/Chroma for semantic search
- **Data Models**: ARGOFloat, ARGOProfile schemas

### **AI & Data Processing**
- **ARGO Ocean Bot**: Rule-based expert system
- **Multi-LLM Support**: OpenAI, Anthropic, Google (optional)
- **NetCDF Processing**: ARGO data ingestion
- **Real-time Analytics**: Live data processing

### **Data Sources**
- **ARGO Global Repository**: ftp.ifremer.fr/ifremer/argo
- **Indian ARGO Project**: https://incois.gov.in/OON/index.jsp
- **INCOIS**: Indian National Centre for Ocean Information Services

## 🎯 Key Components

### **Dashboard Versions**
```
src/dashboard/
├── phase1_enhanced_dashboard.py    # 🌟 Latest with AI chatbot
├── simple_ai_main.py              # ✅ Stable core features
├── complete_argo_dashboard.py     # 🔧 Full-featured
└── working_argo_dashboard.py      # 🚀 Basic functional
```

### **AI & Features**
```
src/features/
├── simple_chatbot.py              # 🤖 ARGO Ocean Bot
├── geospatial_explorer.py         # 🗺️ Interactive maps
├── bgc_comparisons.py             # 🔬 BGC analysis
└── proximity_alerting.py          # ⚠️ Alert system
```

### **Data Integration**
```
src/data_integration/
├── real_argo_connector.py         # 📡 Real ARGO data
└── netcdf_processor.py            # 📊 NetCDF processing
```

### **Database & Storage**
```
src/database/
├── models.py                      # 🗄️ Database schemas
├── vector_db.py                   # 🔍 Vector storage
└── data_loader.py                 # 📥 Data loading
```

## 🌊 ARGO Ocean Bot Capabilities

### **🌡️ Temperature Analysis**
- Surface & depth patterns
- Seasonal variations
- Regional comparisons
- Monsoon impacts

### **🧂 Salinity Studies**
- Salt content patterns
- Freshwater influence
- Ocean circulation
- River discharge effects

### **📊 Data Insights**
- ARGO float interpretation
- Scientific explanations
- Oceanographic context
- Climate connections

### **🗺️ Geographic Knowledge**
- Indian Ocean regions
- Arabian Sea characteristics
- Bay of Bengal patterns
- Coastal influences

## 🚀 Usage Examples

### **Chat with ARGO Ocean Bot**
```
User: "What are the temperature trends in the Arabian Sea?"
Bot: "🌡️ Temperature Analysis - Arabian Sea shows 28-30°C surface temperatures..."

User: "Explain salinity patterns in the Indian Ocean"
Bot: "🧂 Salinity Analysis - Indian Ocean salinity ranges from 34.5-35.5 PSU..."

User: "How does ocean temperature change with depth?"
Bot: "📏 Depth & Pressure Analysis - Temperature decreases with depth..."
```

### **Interactive Features**
- **🗺️ Geospatial Explorer**: Click on map markers for float details
- **📊 BGC Comparisons**: Compare parameters across regions
- **📈 Real Data Analytics**: View temperature/salinity distributions
- **🔄 Data Loading**: Load real ARGO data from official sources

## 🔧 Configuration

### **Environment Variables**
```bash
# Database (Optional)
POSTGRES_HOST=localhost
POSTGRES_DB=argo_data
POSTGRES_USER=your_user

# AI Providers (Optional)
OPENAI_API_KEY=your_key_here
ANTHROPIC_API_KEY=your_key_here
GOOGLE_AI_API_KEY=your_key_here

# Data Sources
ARGO_FTP_HOST=ftp.ifremer.fr
INDIAN_ARGO_URL=https://incois.gov.in/OON/index.jsp
```

### **Dependencies**
- **Core**: streamlit, pandas, numpy, plotly
- **Database**: sqlalchemy, psycopg2
- **AI**: openai, anthropic, google-generativeai
- **Data**: xarray, netcdf4, requests
- **Visualization**: folium, streamlit-folium

## 🎯 Problem Statement Alignment

This system addresses the **FloatChat** problem statement requirements:

✅ **ARGO NetCDF Processing**: Convert to structured formats  
✅ **Vector Database**: FAISS/Chroma for metadata storage  
✅ **RAG Pipeline**: AI-powered query interpretation  
✅ **Interactive Dashboard**: Streamlit with geospatial visualizations  
✅ **Natural Language Interface**: Chatbot for data discovery  
✅ **Indian Ocean Focus**: Specialized ARGO data analysis  

## 🤝 Contributing

1. **Fork the repository**
2. **Create a feature branch**: `git checkout -b feature-name`
3. **Make changes and test**
4. **Commit changes**: `git commit -m "Add feature"`
5. **Push to branch**: `git push origin feature-name`
6. **Create Pull Request**

## 📄 License

MIT License - see LICENSE file for details

## 🙏 Acknowledgments

- **ARGO Program**: Global ocean observation network
- **INCOIS**: Indian National Centre for Ocean Information Services
- **OpenAI/Anthropic/Google**: AI provider APIs
- **Streamlit**: Web application framework
- **Plotly**: Interactive visualization library

## 📞 Support

- **Issues**: Create GitHub issues for bugs/features
- **Documentation**: Check the guides in the repository
- **Community**: Join discussions in GitHub Discussions

---

**🌊 Ready to explore ocean data with AI? Start with the Quick Start Guide!**
# 🌊 ARGO AI System

An AI-powered conversational system for ARGO float data that enables users to query, explore, and visualize oceanographic information using natural language.

## 🚀 Features

- **🤖 Natural Language Interface**: Ask questions about ARGO data in plain English
- **📊 Interactive Visualizations**: Maps, time series, depth profiles, and statistical analysis
- **🗄️ Multi-Database Architecture**: PostgreSQL for structured data, vector databases for semantic search
- **🧠 RAG Pipeline**: Retrieval-Augmented Generation with LLM integration
- **📤 Data Export**: Multiple formats (CSV, Excel, JSON, NetCDF, ASCII)
- **🌍 Geospatial Analysis**: Location-based queries and mapping
- **📈 Real-time Processing**: Live data ingestion from official ARGO repositories

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   User Query    │───▶│  RAG Pipeline   │───▶│   SQL Query     │
│  (Natural Lang) │    │  (LLM + Vector) │    │   Generation    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                                       │
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│  Visualization  │◀───│  Data Results   │◀───│  PostgreSQL DB  │
│   Dashboard     │    │   Processing    │    │  (Structured)   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │
                       ┌─────────────────┐
                       │  Vector DB      │
                       │  (Semantic)     │
                       └─────────────────┘
```

## 📁 Project Structure

```
argo-ai-system/
├── src/
│   ├── data_ingestion/     # NetCDF processing and data pipeline
│   │   └── netcdf_processor.py
│   ├── database/           # Database models and management
│   │   ├── models.py       # SQLAlchemy models
│   │   ├── data_loader.py  # Data loading utilities
│   │   └── vector_db.py    # Vector database (FAISS/Chroma)
│   ├── rag/               # RAG pipeline and LLM integration
│   │   ├── llm_interface.py    # LLM interface
│   │   └── sql_translator.py   # Natural language to SQL
│   ├── dashboard/         # Streamlit dashboard
│   │   ├── main.py        # Main dashboard
│   │   └── chatbot.py     # Advanced chatbot interface
│   └── utils/             # Utility functions
│       └── data_export.py # Data export utilities
├── data/
│   ├── raw/               # Original NetCDF files
│   ├── processed/         # Processed data files
│   ├── exports/           # Exported data
│   └── vector_db/         # Vector database storage
├── config/
│   └── config.env.example # Configuration template
├── demo.py                # Demo and testing script
├── setup.py               # Setup and installation script
└── requirements.txt       # Python dependencies
```

## 🛠️ Installation

### Quick Start

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd argo-ai-system
   ```

2. **Run the setup script**
   ```bash
   python setup.py
   ```

3. **Configure your environment**
   - Edit `config.env` with your database credentials
   - Set `OPENAI_API_KEY` environment variable (optional for demo)

4. **Run the demo**
   ```bash
   python demo.py
   ```

5. **Start the dashboard**
   ```bash
   streamlit run src/dashboard/main.py
   ```

### Manual Installation

1. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Setup PostgreSQL**
   - Install PostgreSQL
   - Create database: `createdb argo_data`
   - Update `config.env` with credentials

3. **Initialize the system**
   ```bash
   python -c "from src.database.models import create_database_schema; create_database_schema()"
   ```

## 🎯 Usage

### Chat Interface

Ask questions in natural language:

```
🤖 "Show me temperature profiles in the Arabian Sea"
🤖 "Find salinity data from March 2023"
🤖 "Compare BGC parameters in the Bay of Bengal"
🤖 "What are the nearest ARGO floats to coordinates 15°N, 72°E?"
```

### Data Sources

The system integrates with official ARGO data repositories:

- **ARGO Global Data Repository**: `ftp.ifremer.fr/ifremer/argo`
- **Indian ARGO Project**: `https://incois.gov.in/OON/index.jsp`
- **ARGO Web Interface**: `https://data-argo.ifremer.fr/argo/`

### Export Formats

- **CSV**: Comma-separated values
- **Excel**: Microsoft Excel format with metadata
- **JSON**: JavaScript Object Notation
- **NetCDF**: Network Common Data Format
- **ASCII**: Text format (space/tab delimited)
- **Parquet**: Columnar storage format

## 🔧 Configuration

### Environment Variables

```bash
# Database Configuration
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=argo_data
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_password

# LLM Configuration
OPENAI_API_KEY=your_openai_api_key
MODEL_NAME=gpt-4
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2

# ARGO Data Sources
ARGO_FTP_HOST=ftp.ifremer.fr
ARGO_FTP_PATH=/ifremer/argo
ARGO_DATA_URL=https://data-argo.ifremer.fr/argo/
INDIAN_ARGO_URL=https://incois.gov.in/OON/index.jsp
```

## 📊 Example Queries

### Location-based Queries
- "Show me all ARGO floats in the Arabian Sea"
- "Find data near the equator between 60°E and 80°E"
- "What floats are closest to Mumbai?"

### Parameter-based Queries
- "Show temperature profiles deeper than 1000m"
- "Find high salinity water (>36) in the Indian Ocean"
- "Compare oxygen levels in different ocean basins"

### Time-based Queries
- "Show me data from March 2023"
- "Find recent profiles from the last 6 months"
- "Compare seasonal temperature variations"

### BGC (Bio-Geo-Chemical) Queries
- "Show chlorophyll-a concentrations in the Bay of Bengal"
- "Find nitrate-rich waters in the Arabian Sea"
- "Compare pH levels across different regions"

### Statistical Queries
- "What is the average temperature in the Indian Ocean?"
- "Show me the maximum salinity recorded"
- "Find the trend in oxygen levels over time"

## 🧪 Testing

Run the comprehensive demo:

```bash
python demo.py
```

This will:
1. Setup database schema
2. Download sample ARGO data
3. Load data into databases
4. Setup vector database
5. Test query processing
6. Test data export
7. Demo natural language queries

## 🚀 Advanced Features

### Custom Visualizations
- Interactive maps with Folium
- Time series with Plotly
- Depth profiles and parameter comparisons
- Statistical analysis and distributions

### Data Quality
- Quality flag handling
- Data validation and cleaning
- Missing data management
- Uncertainty quantification

### Performance Optimization
- Batch processing for large datasets
- Vector database indexing
- Query optimization
- Caching mechanisms

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- **ARGO Program**: For providing the global oceanographic data
- **INCOIS**: Indian National Centre for Ocean Information Services
- **IFREMER**: French Research Institute for Exploitation of the Sea
- **OpenAI**: For LLM capabilities
- **Streamlit**: For the dashboard framework

## 📞 Support

For questions and support:
- Create an issue in the repository
- Check the documentation
- Review the demo script for examples

---

**🌊 Dive deep into ocean data with AI-powered insights!**

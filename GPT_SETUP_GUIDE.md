# 🤖 GPT Integration Setup Guide

## Quick Start - Get Your OpenAI API Key

### Step 1: Create OpenAI Account
1. 🌐 Go to [OpenAI Platform](https://platform.openai.com)
2. 📝 Sign up or log in to your account
3. 📧 Verify your email address

### Step 2: Add Payment Method
1. 💳 Go to [Billing](https://platform.openai.com/account/billing)
2. 💰 Add a credit card or payment method
3. ⚠️ **Note:** OpenAI requires payment for API access (even for free tier)

### Step 3: Get API Key
1. 🔑 Go to [API Keys](https://platform.openai.com/api-keys)
2. ➕ Click "Create new secret key"
3. 📋 Copy the key (starts with `sk-`)
4. 💾 Save it securely - you won't see it again!

### Step 4: Configure in ARGO AI System
1. 🚀 Open the Phase 1 dashboard: http://localhost:8503
2. ⚙️ Go to "Configuration" page
3. 🔑 Paste your API key in the GPT Configuration section
4. 💾 Click "Save API Key"
5. 🧪 Test the integration

## 💰 Pricing Information

### GPT-3.5-turbo (Recommended for testing)
- **Cost:** $0.0015 per 1K input tokens, $0.002 per 1K output tokens
- **Example:** 1000 queries ≈ $2-5
- **Good for:** Testing, development, moderate usage

### GPT-4 (Advanced features)
- **Cost:** $0.03 per 1K input tokens, $0.06 per 1K output tokens
- **Example:** 1000 queries ≈ $30-60
- **Good for:** Production, complex analysis

## 🔧 Configuration Methods

### Method 1: Dashboard Interface (Recommended)
1. Open Phase 1 dashboard
2. Go to Configuration page
3. Use the GPT Configuration interface

### Method 2: Environment File
Edit `config.env`:
```bash
OPENAI_API_KEY=sk-your-key-here
```

### Method 3: Environment Variable
```bash
export OPENAI_API_KEY=sk-your-key-here
```

## 🧪 Testing Your Setup

### Test 1: Dashboard Test
1. Go to "LLM Providers" page
2. Click "🧪 Test GPT Integration"
3. Should see "✅ GPT Integration Working!"

### Test 2: Chat Test
1. Go to "Enhanced AI Chat" page
2. Ask: "Analyze temperature trends in the Arabian Sea"
3. Should get detailed GPT response

### Test 3: Configuration Test
1. Go to "Configuration" page
2. Click "🧪 Test API Key"
3. Should see "✅ API key is valid and working!"

## 🚨 Troubleshooting

### "API key not configured"
- ✅ Check if API key is saved in config.env
- ✅ Restart the dashboard after adding key
- ✅ Verify key starts with `sk-`

### "API key validation failed"
- ✅ Check if key is correct (no extra spaces)
- ✅ Verify account has payment method
- ✅ Check OpenAI service status

### "Rate limit exceeded"
- ✅ Wait a few minutes and try again
- ✅ Check your usage in OpenAI dashboard
- ✅ Consider upgrading your plan

### "Insufficient credits"
- ✅ Add more credits to your OpenAI account
- ✅ Check billing settings

## 💡 Tips for Best Results

### 1. Use GPT-3.5-turbo for Development
- Much cheaper than GPT-4
- Still very capable for oceanographic analysis
- Good for testing and development

### 2. Optimize Your Queries
- Be specific about what you want
- Include context about ARGO data
- Ask for scientific insights

### 3. Monitor Usage
- Check OpenAI dashboard regularly
- Set usage alerts
- Use demo mode for heavy testing

### 4. Example Queries
```
"Analyze temperature trends in the Arabian Sea using ARGO data"
"Compare salinity patterns between different ocean regions"
"What are the key oceanographic features in the Indian Ocean?"
"Explain the thermocline structure from ARGO profiles"
```

## 🎯 What You Get with GPT Integration

### Enhanced AI Chat
- Natural language queries about ocean data
- Scientific insights and interpretations
- Contextual analysis of ARGO profiles

### Advanced Analytics
- Intelligent data interpretation
- Trend analysis and predictions
- Oceanographic expertise

### Better User Experience
- Conversational interface
- Detailed explanations
- Scientific context

## 🔒 Security Best Practices

1. **Never share your API key**
2. **Don't commit keys to version control**
3. **Use environment variables in production**
4. **Monitor usage regularly**
5. **Set up usage alerts**

## 📞 Support

### OpenAI Support
- 📧 [OpenAI Help Center](https://help.openai.com)
- 💬 [OpenAI Community](https://community.openai.com)

### ARGO AI System Support
- 🐛 Report issues in the dashboard
- 📖 Check the documentation
- 🔧 Use demo mode for testing

---

**Ready to get started?** 🚀

1. Get your API key from OpenAI
2. Configure it in the dashboard
3. Start asking questions about ocean data!

**Happy analyzing!** 🌊🤖

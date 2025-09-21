# AI Newsletter Generator

An intelligent newsletter generation system that automatically creates professional HTML newsletters from CSV project data and latest AI news. Built with CrewAI agents and designed for AWS Lambda deployment.

## 🚀 Features

- **Automated Newsletter Generation**: Creates professional HTML newsletters from CSV data
- **AI News Integration**: Fetches latest AI/ML news from multiple sources via RSS feeds
- **Multi-Agent System**: Uses CrewAI framework with specialized agents for different tasks
- **AWS Integration**: Reads from S3, processes with Lambda, and saves output to S3
- **Responsive Design**: Email-client friendly HTML with inline CSS
- **Docker Support**: Containerized for easy AWS Lambda deployment

## 🏗️ Architecture

The system uses a multi-agent approach with CrewAI:

1. **PDF Processor Agent**: Extracts and processes content from CSV data
2. **Content Collector Agent**: Organizes project information for newsletter
3. **AI News Collector Agent**: Fetches latest AI news from RSS feeds
4. **Summarizer & Writer Agent**: Creates engaging newsletter content
5. **Editor & Formatter Agent**: Polishes and formats the content
6. **Designer Agent**: Generates final HTML newsletter and saves to S3

## 📋 Prerequisites

- Python 3.11+
- AWS Account with appropriate permissions
- Docker (for deployment)
- AWS CLI configured

## 🔧 Installation & Setup

### 1. Clone the Repository

```bash
git clone <your-repo-url>
cd NewsLetterAgentic
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Environment Configuration

Create a `.env` file with the following variables:

```env
# AWS Configuration
AWS_REGION=us-east-1
INPUT_BUCKET=your-newsletter-input-bucket
OUTPUT_BUCKET=your-newsletter-output-bucket

# LLM Configuration  
LLM_MODEL=anthropic.claude-3-5-sonnet-20240620-v1:0

# Optional: AWS Credentials (if not using IAM roles)
AWS_ACCESS_KEY_ID=your-access-key
AWS_SECRET_ACCESS_KEY=your-secret-key
```

### 4. Prepare Sample Data

Upload your CSV file to the S3 input bucket. The CSV should have the following structure:

```csv
Project_name,Team,Description,Status
AI Document Scanner,Alpha,Machine learning system for automated document processing.,In Progress
Smart Chatbot Assistant,Beta,Conversational AI for customer service automation.,Completed
```

## 🖥️ Local Development

### Running the Application

```bash
python main.py
```

This will:
1. Read the latest CSV from your S3 input bucket
2. Collect AI news from RSS feeds
3. Generate a professional newsletter
4. Save the HTML output to your S3 output bucket

### Testing with Sample Data

Use the provided `sample_data.csv` for testing:

```bash
# Upload sample data to your S3 bucket
aws s3 cp sample_data.csv s3://your-newsletter-input-bucket/
```

## 🔄 How It Works

1. **Data Input**: The system reads CSV files from an S3 bucket containing project information
2. **News Collection**: RSS feeds are parsed to collect latest AI/ML news
3. **Content Processing**: CrewAI agents process and organize the content
4. **Newsletter Generation**: Professional HTML newsletter is generated with:
   - Company branding (customizable logo)
   - Project updates organized by team
   - Latest AI news section with clickable links
   - Responsive email-friendly design
5. **Output**: Final newsletter is saved to S3 output bucket

## 📧 Newsletter Structure

The generated newsletter includes:

- **Header**: Company logo and current month
- **Projects Section**: Organized project updates with status indicators
- **AI News Section**: Latest industry news with summaries and links
- **Footer**: Company information and rights

## 🎨 Customization

### Company Branding

Update the `LOGO_BASE64` variable in `main.py` with your company logo:

```python
LOGO_BASE64 = "your-base64-encoded-logo-here"
```

### Company Name

Update company references in the designer agent configuration:

```python
# Change "TECHCORP" to your company name
"Company NAME IS YOUR_COMPANY_NAME according to this do all styling"
```

### Project Images

Add project-specific images by updating the `PROJECT_IMAGES_BASE64` dictionary.

## 📊 Data Format

### Input CSV Format

| Column | Description | Example |
|--------|-------------|---------|
| Project_name | Name of the project | "AI Document Scanner" |
| Team | Team responsible | "Alpha" |
| Description | Project description | "ML system for document processing" |
| Status | Current status | "In Progress" |

### Supported Status Values

- `In Progress`
- `Completed` 
- `Testing`
- `Prototype`

## 🔍 Troubleshooting

### Common Issues

1. **Missing CSV Files**: Ensure CSV files are uploaded to the correct S3 bucket
2. **Permission Errors**: Verify AWS credentials and S3 bucket permissions
3. **LLM Errors**: Check AWS Bedrock service availability in your region
4. **Memory Issues**: Increase Lambda memory allocation for large datasets

### Debug Mode

Enable verbose logging by setting agents' `verbose=True` parameter.

## 📈 Performance

- **Processing Time**: ~2-5 minutes for 20 projects + news collection
- **Memory Usage**: ~512MB-1GB depending on content size
- **Cost**: Primarily AWS Bedrock API calls (~$0.01-0.05 per newsletter)

## 🔒 Security

- All sensitive data should be stored in environment variables
- Use IAM roles instead of hardcoded AWS credentials
- Regularly rotate API keys and access tokens
- Ensure S3 buckets have appropriate access policies

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙋‍♂️ Support

For questions and support:
- Create an issue in the GitHub repository
- Check the AWS deployment guide for setup assistance
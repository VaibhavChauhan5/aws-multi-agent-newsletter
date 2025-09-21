import os
os.environ["CHROMA_DB_DIR"] = "/tmp"
os.environ["CHROMA_TENANT_DIR"] = "/tmp"
os.environ["CHROMA_DATA_PATH"] = "/tmp"
os.environ["HOME"] = "/tmp"
os.environ["XDG_DATA_HOME"] = "/tmp"
os.environ["XDG_CONFIG_HOME"] = "/tmp"
import pandas as pd
import boto3
from crewai import Agent, Task, Crew ,tools
from crewai_tools import FileWriterTool 
from crewai import LLM 
from dotenv import load_dotenv
import nltk
import feedparser
from datetime import datetime
import io

# Custom S3 File Writer Tool
class S3FileWriterTool(tools.BaseTool):
    name: str = "s3_file_writer"
    description: str = "Write content directly to S3 bucket"

    def _run(self, content: str, filename: str = "newsletter.html"):
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            s3_key = f"newsletters/newsletter_{timestamp}_{filename}"
            
            s3_client.put_object(
                Bucket=OUTPUT_BUCKET,
                Key=s3_key,
                Body=content,
                ContentType='text/html'
            )
            
            s3_url = f"s3://{OUTPUT_BUCKET}/{s3_key}"
            print(f"HTML file saved to S3: {s3_url}")
            return f"File successfully saved to {s3_url}"
            
        except Exception as e:
            error_msg = f"Error saving file to S3: {str(e)}"
            print(error_msg)
            return error_msg

nltk.download('punkt')

load_dotenv()

# S3 and Bedrock clients
s3_client = boto3.client('s3', region_name='us-east-1')
bedrock = boto3.client("bedrock-runtime", region_name="us-east-1")

# S3 bucket configuration
INPUT_BUCKET = os.environ.get('INPUT_BUCKET', 'your-newsletter-input-bucket')  # CSV input bucket
OUTPUT_BUCKET = os.environ.get('OUTPUT_BUCKET', 'your-newsletter-output-bucket')  # HTML output bucket

# Company logo as base64 - replace with your company logo
LOGO_BASE64 = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg=="  # Placeholder 1x1 transparent pixel

# Use a supported Claude model for Bedrock on-demand
llm = LLM(
    model=os.environ.get("LLM_MODEL", "anthropic.claude-3-5-sonnet-20240620-v1:0"),
    temperature=0.2,
    aws_region_name=os.environ.get("AWS_REGION", "us-east-1")
)

def get_latest_csv_from_s3(bucket_name):
    """Get the latest CSV file from S3 bucket based on timestamp"""
    try:
        response = s3_client.list_objects_v2(Bucket=bucket_name, Prefix='')
        csv_files = [obj for obj in response.get('Contents', []) if obj['Key'].endswith('.csv')]
        
        if not csv_files:
            raise Exception(f"No CSV files found in bucket {bucket_name}")
        
        # Sort by LastModified timestamp to get the latest file
        latest_file = sorted(csv_files, key=lambda x: x['LastModified'], reverse=True)[0]
        
        print(f"Latest CSV file: {latest_file['Key']} (Modified: {latest_file['LastModified']})")
        
        # Download and read the CSV file
        response = s3_client.get_object(Bucket=bucket_name, Key=latest_file['Key'])
        csv_content = response['Body'].read()
        
        # Create DataFrame from CSV content
        df = pd.read_csv(io.StringIO(csv_content.decode('utf-8')))
        return df, latest_file['Key']
        
    except Exception as e:
        print(f"Error reading CSV from S3: {str(e)}")
        raise

def save_html_to_s3(html_content, bucket_name, file_name):
    """Save HTML content to S3 bucket"""
    try:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        s3_key = f"newsletters/newsletter_{timestamp}_{file_name}"
        
        s3_client.put_object(
            Bucket=bucket_name,
            Key=s3_key,
            Body=html_content,
            ContentType='text/html'
        )
        
        print(f"HTML file saved to S3: s3://{bucket_name}/{s3_key}")
        return s3_key
        
    except Exception as e:
        print(f"Error saving HTML to S3: {str(e)}")
        raise



# Base64 strings for project images from text files
def load_base64_from_file(file_path):
    """Load base64 string from file or return placeholder"""
    try:
        if os.path.exists(file_path):
            with open(file_path, 'r') as file:
                return file.read().strip()
        else:
            print(f"Warning: {file_path} not found, using placeholder")
            return "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg=="  # 1x1 transparent pixel
    except Exception as e:
        print(f"Error loading base64 from {file_path}: {str(e)}")
        return "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8/5+hHgAHggJ/PchI7wAAAABJRU5ErkJggg=="  # 1x1 transparent pixel

# Load project images from text files (or use placeholders if files don't exist)
PROJECT_IMAGES_BASE64 = {
    "AI Screening Resume": load_base64_from_file("ai_resume_screening.txt"),
    "Security Cameras": load_base64_from_file("AI-security-camera.txt"),
    "Self Driving Cars": load_base64_from_file("ai_driving_safe.txt"),
    "Fraud Detection": load_base64_from_file("fraud_detection.txt")
}

# Use base64 string for logo
def get_logo_img_tag():
    return f'<img src="data:image/png;base64,{LOGO_BASE64}" alt="TechCorp Logo" style="height:50px;">'

# Get project image tag by name, with auto-sizing for email
def get_project_img_tag(project_name, width=80, height=80):
    base64_str = PROJECT_IMAGES_BASE64.get(project_name)
    if base64_str:
        return f'<img src="data:image/png;base64,{base64_str}" alt="{project_name} Image" style="width:{width}px;height:{height}px;object-fit:contain;">'
    return ""

# Read latest CSV File from S3
df, csv_filename = get_latest_csv_from_s3(INPUT_BUCKET)
print(f"Loaded CSV with {len(df)} rows and columns: {list(df.columns)}")

# Get logo img tag
logo_img_tag = get_logo_img_tag()
print("Logo img tag generated.")

# Example usage: get_project_img_tag("AI Screening Resume")
# In your HTML generation, for each project, use get_project_img_tag(project_name) to embed the image.

# Define direct CSV reader tool
class DirectCSVRetriever(tools.BaseTool):
    name: str = "direct_csv_retriever"
    description: str = "Directly reads and retrieves content from CSV file without embeddings for newsletter sections."

    def _run(self, num_items: int = 8):
        try:
            # Get all available data
            results = []
            
            # Assume first column is title/name and second is description/content
            title_col = df.columns[0]
            content_col = df.columns[1] if len(df.columns) > 1 else df.columns[0]
            
            # Get a random sample of items for variety
            sample_size = min(num_items, len(df))
            sampled_df = df.sample(n=sample_size, random_state=42)
            
            for _, row in sampled_df.iterrows():
                title = str(row[title_col])
                content = str(row[content_col])
                results.append(f"{title}: {content}")
            
            return "\n\n".join(results)
            
        except Exception as e:
            return f"Error reading CSV: {str(e)}"

tool = DirectCSVRetriever()


class NewsCollectorFeedparser(tools.BaseTool):
    name: str = "collect_news_feedparser"
    description: str = "Collect latest news articles from given websites using RSS feeds and feedparser."

    def _run(self, max_articles: int = 5) -> list[dict]:
        
        NEWS_SITES = [
            "https://arstechnica.com/tag/artificial-intelligence/",
            "https://www.technologyreview.com/feed/ai/",
            "https://www.analyticsvidhya.com/blog/category/artificial-intelligence/feed/",
            "https://venturebeat.com/category/ai/feed/",
            "https://thenextweb.com/feed/",
            "https://syncedreview.com/feed/",
            "https://www.marktechpost.com/category/artificial-intelligence/"
        ]
        news_data = []
        for site in NEWS_SITES:
            # Try common RSS feed paths
            rss_url = None
            if site.endswith("/"):
                site = site[:-1]
            for path in ["/rss.xml", "/rss", "/feed", "/feeds", "/news/rss.xml", "/news/rss"]:
                test_url = site + path
                try:
                    feed = feedparser.parse(test_url)
                    if feed.entries:
                        rss_url = test_url
                        break
                except Exception:
                    continue
            # Fallback to site itself if no RSS found
            if not rss_url:
                print(f"No RSS feed found for {site}, trying site directly.")
                feed = feedparser.parse(site)
            else:
                feed = feedparser.parse(rss_url)
            if not feed.entries:
                print(f"No news found for {site}")
                continue
            for entry in feed.entries[:max_articles]:
                title = entry.get("title", "No Title")
                summary = entry.get("summary", entry.get("description", ""))
                url = entry.get("link", site)
                news_item = {
                    "title": title,
                    "summary": summary,
                    "url": url
                }
                news_data.append(news_item)
        return news_data

newstool_feedparser = NewsCollectorFeedparser()

# PDF Processing Agent
pdf_processor = Agent(
    llm=llm,
    role="Extract exact important information from csv data for newsletter creation",
    goal="Extract and process content, links, and images from the csv text from tool to provide structured data for newsletter creation.",
    backstory="An expert document processor specialized in extracting meaningful content from csv file. Skilled at identifying important text, extracting links, and locating images while organizing the information in a structured format for further processing.",
    allow_delegation=False,
    verbose=True,
    reasoning=False,  # Set to False to avoid reasoning errors
    max_rpm=20,
    max_iter=10,
    tools=[tool]  # Use chromatool to access embedded data
)

# Content Collector Agent
content_collector = Agent(
    llm=llm,
    role="Project Information Extractor",
    goal="Extract exact and organize project titles, descriptions, team names (alpha, theta, etc.), and status information from CSV data to create a comprehensive project overview for the newsletter.",
    backstory="A detail-oriented data analyst specialized in mining project information from CSV files and structured data sources. Expert at identifying and extracting project titles, team compositions, current status updates, and detailed descriptions to create organized, accurate project summaries for company communications.IMPORTANT - Ensure ALL projects from the CSV are included in the output, regardless of the number.",
    allow_delegation=False,
    verbose=True,
    reasoning=False,  # Set to False to avoid reasoning errors
    max_rpm=20,
    max_iter=10,
    tools=[tool]  # Use the direct CSV retriever tool
)

# AI News Collector Agent
ai_news_collector = Agent(
    llm=llm,
    role="AI Technology News Collector",
    goal="Collect the latest news articles about AI, ML, deep learning, new model releases, and cutting-edge AI developments ENGLISH LANGUAGE ONLY",
    backstory="An AI research specialist who tracks the rapidly evolving landscape of artificial intelligence. You excel at finding the most relevant and impactful news about new AI models, breakthroughs in machine learning, deep learning advancements, and emerging AI technologies across multiple reliable sources.",
    allow_delegation=False,
    verbose=True,
    reasoning=False,
    max_rpm=20,
    max_iter=10,
    tools=[newstool_feedparser]  # Use the improved news collection tool
)

# Summarizer & Writer Agent
summarizer_writer = Agent(
    llm=llm,
    role="Summarizer & Writer",
    goal="Convert ALL collected content into concise, engaging newsletter sections, ensuring every single project from the data source is included without exception.",
    backstory="A skilled writer who can summarize long articles and transform them into short, engaging snippets with clear headlines. You are meticulous about including ALL projects in the newsletter, regardless of how many there are (15, 20, or more), making sure none are omitted while maintaining reader engagement.",
    allow_delegation=False,
    verbose=True,
    reasoning=False,  # Set to False to avoid reasoning errors
    max_rpm=20,
    max_iter=15,  # Increased iterations to handle more content
)

# Editor & Formatter Agent
editor_formatter = Agent(
    llm=llm,
    role="Editor & Formatter",
    goal="Polish the draft and format the content into a clean newsletter structure with projects organized in a consistent, easy-to-read format.",   
    backstory="A professional editor who ensures correct grammar, smooth flow, and well-organized sections. Excels at presenting project information in visually appealing formats with clear headings, consistent spacing, and logical grouping to enhance readability. Creates professional, scannable content that highlights key project details while maintaining overall newsletter cohesion.",
    allow_delegation=False,
    verbose=True,
    reasoning=False,  # Set to False to avoid reasoning errors
    max_rpm=20,
    max_iter=15,
)

# Create S3 file writer tool instance
s3_file_writer = S3FileWriterTool()


# Designer Agent
designer = Agent(
    llm=llm,
    role="Designer",
    goal="Generate a professional, email-client friendly newsletter in a single HTML file with inline CSS and proper layout, then save it directly to S3.",
    backstory=(
        "A skilled email template designer who ensures the newsletter is clean, "
        "responsive, and works across major email clients (Gmail, Outlook, Apple Mail). "
        "Specializes in table-based layouts and inline CSS styling for compatibility. "
        "Your task is to create **Outlook/Gmail-compatible HTML email newsletters** using table-based layouts and inline CSS. "
        "Always use this base64-encoded logo image: "
        f"{logo_img_tag} "
        "For projects, use project images when project names match: AI Screening Resume, Security Cameras, Self Driving Cars, Fraud Detection. "
        f"Use get_project_img_tag(project_name) to add project images. "
        "You have access to an S3 file writer tool to save the final HTML directly to S3."
        ),
    tools=[s3_file_writer],
    allow_delegation=False,
    verbose=True,
    reasoning=False,
    max_rpm=20,
    max_iter=12,
)


# Tasks Definition

# PDF Processing Task
pdf_extraction = Task(
    description="""Extract content basically the projects are going on in company, links, and images from the provided file. Process ALL PAGES of the data to identify: 
    1) Main content and key information from each page
    2) All hyperlinks and URLs throughout the document
    3) Image descriptions and locations across all pages
    4) Important sections and headings from the entire document
    5) Tables and structured data from all pages
    6) Page numbers and organization structure
    Ensure complete processing of multi-page documents and organize this information in a structured format for newsletter creation.""",
    expected_output="A comprehensive structured report containing: complete extracted text content from all pages, list of all links found throughout the document, image descriptions/locations from all pages, key sections organized by importance and page location, and any tables or structured data with page references.",
    agent=pdf_processor 
)

# Content Collection Task
collect_content = Task(
    description="Use the direct_csv_retriever tool to read ALL project data from the CSV file without exception and organize it into newsletter-ready content. Extract important information about every single ongoing company project (whether there are 15, 19, or more projects) including project titles, descriptions, team information, and current status. Ensure that no projects are omitted, and every project in the CSV must be included in the final output. Focus on creating engaging content for the newsletter while maintaining complete coverage of all projects.IMPORTANT - Ensure ALL projects from the CSV are included in the output, regardless of the number.",
    expected_output="A comprehensive structured list containing ALL projects from the CSV data without exception, with each project's title, description, team information, and current status organized in an engaging format suitable for a company newsletter. If there are 15, 19, or any number of projects, every single one must be included.",
    context=[pdf_extraction],
    agent=content_collector
)
# News Collection Task
ai_news_collector_task = Task(
    description="Collect the 10 most important and recent news articles about AI, ML, deep learning, new model releases, and cutting-edge AI developments. Ensure each article includes its title, summary, and complete URL link.",
    expected_output="A list of most important 10 recent and relevant news articles related to AI and machine learning, with each entry containing the article title, summary, and the complete URL link.",
    context=[collect_content],
    agent=ai_news_collector
)

# Summarize and Write Task
summarize_and_write = Task(
    description="Summarize the collected content into short, engaging text suitable for a newsletter. IMPORTANT: Include ALL projects from the CSV file without exception - whether there are 15, 20, or more projects, IMPORTANT - every single one must be included. Create compelling headlines based on the original project titles from the CSV file. Write project descriptions that accurately reflect the original descriptions provided in the CSV file while making them concise and engaging. Each project should maintain the core details from its original description. Do not skip or omit any projects regardless of the total count. Ensure all hyperlinks are properly formatted, functional, and relevant to the content. Verify that all section titles are clear, descriptive, and properly formatted.",
    expected_output="Newsletter draft containing ALL projects from the CSV without exception, with accurate headlines matching original project titles, descriptions that faithfully reflect the original CSV content while being engaging (2-3 sentences each), and properly formatted, functional links. If there are 15, 20, or any number of projects, every single one must be included. All titles should be consistent in style and clearly describe their sections.",
    context=[collect_content, ai_news_collector_task],
    agent=summarizer_writer,
)

# Edit and Format Task
edit_and_format = Task(
    description="""Review and polish the draft, fix grammar, and format the content into a neat newsletter layout. For the projects section:
    1. Organize projects in a two-column layout with projects displayed side by side
    2. For large project counts (15, 20, or more), group them into logical categories if possible
    3. Ensure consistent formatting with clear visual separation between projects
    4. Each project should have a bold headline, concise description, and maintain readability
    5. Balance the columns to ensure the layout looks professional
    6. IMPORTANT: Keep all team names EXACTLY as they appear in the CSV file without any modifications
    7. IMPORTANT: Keep all project descriptions EXACTLY as they appear in the CSV file without changing content
    
    Ensure proper flow and organization of the PDF-derived content. Add a section at the end titled 'Latest in AI World' that includes all the links extracted from websites with brief descriptions of each AI news article.""",
    expected_output="Polished newsletter text with proper grammar, smooth flow, and clear structure ready for design. Projects are organized in a visually appealing two-column layout that handles large numbers effectively. Team names and project descriptions are preserved exactly as they appear in the CSV file. Includes a 'Latest in AI World' section at the end with all the extracted website links and brief descriptions of recent AI developments.",
    context=[summarize_and_write, ai_news_collector_task],
    agent=editor_formatter,
)


# Design Email Template Task
design_email_template = Task(
    description=f"""
    Generate a modern, Outlook/Gmail-compatible HTML newsletter (600-700px wide, table-based, black theme, dark orange highlights). 
    Include:
    - Company NAME IS TECHCORP according to this do all styling
    - Header layout: small company logo in top LEFT corner using this base64 image: {logo_img_tag}, with title and Ongoing month in top RIGHT corner
    - Ongoing AI projects section (with project title and description). For each project, if it matches one of these names: "AI Screening Resume", "Security Cameras", "Self Driving Cars", "Fraud Detection", include the corresponding project image using get_project_img_tag(project_name).
    - 'Latest in AI Updates' section with news items and clickable hyperlinks
    - Footer with company rights.
    - All CSS inline and email-client friendly
    
    IMPORTANT: 
    - Use this exact base64 logo image in your HTML: {logo_img_tag}

    After generating the HTML content, use the s3_file_writer tool to save it directly to S3 with filename 'newsletterpdf.html'.
    Call the tool like: s3_file_writer(content=your_html_content, filename='newsletterpdf.html')
    """,
    expected_output="Professional HTML newsletter with projects and latest AI news, fully formatted, and saved directly to S3.",
    context=[edit_and_format],
    agent=designer,
)

# Create and Run the Crew
crew = Crew(
    agents=[pdf_processor, content_collector, ai_news_collector, editor_formatter, designer],
    tasks=[pdf_extraction, collect_content, ai_news_collector_task, summarize_and_write, edit_and_format, design_email_template],
    verbose=True,
    max_rpm=100,
)

def lambda_handler(event, context):
    """AWS Lambda handler function"""
    try:
        # Execute the crew (this will save the HTML directly to S3)
        result = crew.kickoff()
        
        # The file is already saved to S3 by the designer agent
        # Extract the S3 location from the result if needed
        
        return {
            'statusCode': 200,
            'body': {
                'message': 'Newsletter generated and saved to S3 successfully',
                'input_csv': csv_filename,
                'output_s3_bucket': OUTPUT_BUCKET,
                'crew_result': str(result)
            }
        }
        
    except Exception as e:
        print(f"Error in lambda_handler: {str(e)}")
        return {
            'statusCode': 500,
            'body': {
                'error': str(e)
            }
        }

# For local testing
if __name__ == "__main__":
    result = crew.kickoff()
    print("Final Newsletter HTML saved locally and to S3")

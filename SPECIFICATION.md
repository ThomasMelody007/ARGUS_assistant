# ARGUS Assistant — Application Specification

**Your personal intelligence system.**

## 1. Project Overview

ARGUS Assistant is an advanced, JARVIS-inspired personal AI assistant for Windows, built primarily in Python.

It functions as a central intelligence system for personal life management, finances, productivity, computer control, research, global intelligence and the wider ARGUS application ecosystem.

The application must prioritise:

- Local-first artificial intelligence.
- Privacy and security.
- Intelligent automation.
- Reliability and performance.
- Personalisation.
- Modular architecture.
- Expandability.
- Premium user experience.
- Optional cloud-based AI capabilities.

The final objective is to create a personal AI operating assistant capable of managing multiple aspects of everyday digital life through one central application.

## 2. AI Intelligence System

Develop a comprehensive AI intelligence engine supporting:

- Natural AI conversations.
- Local and cloud AI models.
- Automatic CPU, GPU, RAM and VRAM detection.
- Hardware-based AI model recommendations.
- Automatic configuration of supported AI models.
- Multiple AI providers.
- AI model switching.
- Offline functionality.
- Streaming AI responses.
- Conversation history.
- Personalised responses based on previous conversations.
- Specialist AI agents.
- Automatic selection of suitable agents and models.
- Graceful handling of unavailable models and providers.

Local processing should be prioritised wherever practical. Cloud processing must be optional and clearly identified.

## 3. Voice Assistant

Develop a natural, interactive voice assistant supporting:

- Natural-sounding text-to-speech.
- Speech-to-text recognition.
- Custom wake words, including "Hey ARGUS".
- Continuous conversational mode.
- Push-to-talk functionality.
- Adjustable voice, speed and volume.
- Interruptible spoken responses.
- Voice-controlled application launching.
- Optional microphone and camera integration.
- Listening, processing and speaking indicators.
- Microphone device selection.
- Voice privacy controls.

The experience should feel like communicating with a personal AI assistant rather than using a traditional chatbot.

## 4. Personal Morning Briefing

Develop an automated morning briefing agent capable of generating personalised written and spoken briefings.

### Briefing contents

- Current date and time.
- Local weather and forecast.
- Calendar and appointments.
- University timetable.
- Important unread emails.
- Upcoming deadlines.
- Reminders and outstanding tasks.
- Personalised news headlines.
- Traffic and travel information.
- Upcoming bills and subscriptions.
- Bank account balances.
- Recent transactions.
- Investment portfolio performance.
- Computer and system notifications.
- Fitness and recovery statistics.
- Global intelligence developments.
- Relevant economic and financial developments.

### Customisation

- Configurable briefing schedule.
- Selectable information categories.
- Adjustable briefing length.
- Custom voice settings.
- Written and audio formats.
- Manual briefing generation.
- Briefing history.
- Links to relevant information sources.

Unavailable integrations must be clearly identified rather than producing fabricated information.

## 5. Personal Finance System

### 5.1 Banking

Develop a secure personal banking dashboard supporting:

- Consent-based bank account integration.
- Multiple bank accounts.
- Current and savings account balances.
- Combined available funds.
- Transaction history.
- Automatic spending categorisation.
- Income and expenditure tracking.
- Monthly spending reports.
- Budget management.
- Upcoming payments and direct debits.
- Subscription detection.
- Unusual transaction notifications.
- Manual transaction entry.
- Bank statement imports.

Banking integrations must use authorised APIs where available.

### 5.2 Investments

Develop an investment management dashboard supporting:

- Investment portfolio tracking.
- Stocks, ETFs, funds and cryptocurrencies.
- Live or delayed market prices with clear labels.
- Daily and historical portfolio performance.
- Profit and loss calculations.
- Dividend tracking.
- Investment allocation charts.
- Investment watchlists.
- Historical performance graphs.
- Investment growth projections.
- Adjustable projection assumptions.
- Supported investment platform integrations.
- Manual portfolio entry.

### 5.3 Financial Intelligence

Implement:

- Combined net worth tracking.
- Savings goals and progress.
- Monthly financial summaries.
- Spending pattern analysis.
- Cash flow forecasting.
- Conversational financial questions.
- Personalised financial news.
- Portfolio-related financial insights.

### 5.4 Financial Security

- Financial integrations must be read-only by default.
- Banking credentials must never be exposed to AI models.
- Financial data must be securely stored.
- External processing requires appropriate consent.
- ARGUS Assistant must not autonomously transfer money, make purchases or execute investment trades.
- Investment forecasts must clearly communicate uncertainty.

## 6. Global Intelligence and Predictive Financial Analysis

Develop an advanced intelligence subsystem integrating with OSIRIS.

Platform: https://osirisai.live/

API documentation: https://osirisai.live/docs

OSIRIS is an open-source global intelligence, situational awareness and cybersecurity reconnaissance platform powered by publicly available data.

ARGUS Assistant should combine global intelligence, alternative financial data, historical market information and artificial intelligence to identify emerging economic trends, market risks and potential investment opportunities.

### 6.1 OSIRIS Integration

- Integration with documented OSIRIS APIs.
- Hosted OSIRIS instance support.
- Locally self-hosted OSIRIS instance support.
- Real-time and scheduled intelligence collection.
- Commercial aviation and aggregate flight activity analysis.
- Maritime traffic analysis.
- Shipping route analysis.
- Port congestion monitoring.
- Satellite imagery analysis where suitable imagery is available.
- Natural disaster monitoring.
- Severe weather intelligence.
- Geopolitical event monitoring.
- International news analysis.
- Cyber threat intelligence.
- Global supply chain monitoring.
- Energy and commodity intelligence.
- Interactive global intelligence map.

Actual API availability, supported endpoints and licensing requirements must be verified during implementation.

### 6.2 Predictive Intelligence Engine

Develop a statistical analysis and machine learning engine capable of:

- Identifying emerging patterns.
- Detecting abnormal activity.
- Finding correlations between global events and financial markets.
- Analysing historical economic trends.
- Generating probabilistic market forecasts.
- Identifying potentially affected companies and industries.
- Assessing supply chain risks.
- Analysing energy and commodity markets.
- Detecting changes in international trade.
- Analysing aggregate commercial travel activity.
- Generating short, medium and long-term economic scenarios.
- Continuously evaluating historical prediction accuracy.

### 6.3 Historical Data and Model Evaluation

- Maintain a timestamped local intelligence database.
- Store historical market and alternative data.
- Record predictions and their supporting evidence.
- Compare predicted outcomes against actual outcomes.
- Support historical backtesting.
- Support paper trading.
- Prevent look-ahead bias.
- Prevent training and evaluation data leakage.
- Compare models against simple statistical benchmarks.
- Detect deteriorating model accuracy.
- Record successful and unsuccessful predictions.
- Display prediction uncertainty.
- Display data coverage limitations.

### 6.4 Personal Portfolio Intelligence

- Identify relevant economic developments.
- Identify relevant geopolitical developments.
- Monitor company and industry exposure.
- Generate personalised portfolio risk reports.
- Analyse portfolio diversification.
- Identify potential vulnerabilities to global events.
- Generate scenario-based portfolio impact estimates.
- Provide real-time and scheduled intelligence notifications.
- Explain supporting evidence behind forecasts.

### 6.5 Morning Briefing Integration

Include:

- Overnight market performance.
- Significant global developments.
- Aviation and maritime trends.
- Supply chain disruptions.
- Commodity and energy market developments.
- Upcoming economic announcements.
- Potential portfolio implications.
- Forecast uncertainty.
- Changes to previous intelligence assessments.

### 6.6 Intelligence Reliability

- Use publicly available, authorised and appropriately licensed data.
- Prioritise aggregate economic activity rather than tracking private individuals.
- Distinguish verified observations from analytical interpretations and speculative forecasts.
- Never fabricate market signals, intelligence reports, accuracy statistics or confidence scores.
- Clearly identify unavailable, incomplete and outdated data.
- Use paper trading for investment strategy testing.
- Never autonomously execute real financial transactions.

## 7. Research Assistant

Develop a comprehensive research assistant supporting:

- Internet research with source citations.
- Local document search.
- PDF analysis.
- Word document analysis.
- Excel spreadsheet analysis.
- Text document analysis.
- Document summarisation.
- Multiple-document comparison.
- Research report generation.
- Local semantic search.
- Personal notes and knowledge base search.
- Image analysis.
- Research history.
- Detection of outdated or potentially unreliable information.

Research outputs must clearly distinguish verified information from assumptions and identify relevant sources.

## 8. Coding Assistant

Develop an integrated software development assistant supporting:

- Code generation.
- Code explanation.
- Debugging assistance.
- Project creation.
- Local codebase analysis.
- Programming language detection.
- Git integration.
- GitHub integration.
- Repository management.
- Code review.
- Automated testing.
- Documentation generation.
- Terminal integration.
- Development environment monitoring.

Potentially destructive commands, sensitive file access and significant external changes must require appropriate user authorisation.

## 9. Computer Control and Monitoring

Implement Windows computer management capabilities:

- Open and close applications.
- Search for files and folders.
- Manage approved files and directories.
- Control system volume.
- Control supported system settings.
- Launch websites.
- Manage running processes.
- Monitor CPU usage.
- Monitor GPU usage.
- Monitor RAM usage.
- Monitor hardware temperatures.
- Monitor storage.
- Detect hardware information.
- Monitor network activity.
- Generate system health reports.
- Execute approved commands and scripts.
- Create custom voice-controlled automations.

Example commands:

- "ARGUS, open Visual Studio Code."
- "ARGUS, how much RAM am I using?"
- "ARGUS, find my latest university assignment."
- "ARGUS, check my emails."
- "ARGUS, how much money have I spent this month?"
- "ARGUS, how are my investments performing?"

All sensitive, destructive or irreversible operations must respect user permissions and confirmation requirements.

## 10. Personal Memory System

Develop a persistent personal memory system capable of remembering:

- Personal preferences.
- Previous conversations.
- Important dates.
- Personal goals.
- University commitments.
- Projects.
- Frequently used applications.
- Custom commands.
- User routines.

### Memory management

- Short-term memory.
- Long-term memory.
- Semantic memory retrieval.
- Searchable memory interface.
- View, edit and delete memories.
- Memory export.
- Configurable memory permissions.
- Sensitive information encryption.

Users must have control over what ARGUS Assistant remembers and how memories are used.

## 11. Productivity and Life Management

Implement:

- Calendar management.
- Email summaries.
- Email drafting.
- Task management.
- Reminders and alarms.
- Habit tracking.
- Personal goal tracking.
- University assignment management.
- Daily and weekly schedules.
- Automated weekly reviews.
- Personal notes.
- Recurring routines.
- Notification management.

External integrations must use authorised APIs and appropriate permissions.

## 12. ARGUS Ecosystem Integration

ARGUS Assistant should act as the central intelligence system for other ARGUS applications.

| Application | Integration |
|---|---|
| ARGUS System | Computer health and hardware monitoring |
| ARGUS Sentinel | Network monitoring and security alerts |
| ARGUS Vision | Camera status and authorised computer vision features |
| ARGUS Performance | Fitness, running, rowing and recovery statistics |
| ARGUS Identity | Device information and supported identity management features |
| Future ARGUS applications | Expandable integration through a standardised API |

Implement a modular integration framework supporting:

- Application availability detection.
- Connection status.
- Standardised API communication.
- Integration-specific permissions.
- Error handling.
- Integration configuration.
- Data synchronisation.
- Unified notifications.

Users should be able to access supported information from other ARGUS applications without manually opening each application.

## 13. AI Agent System

Create specialist agents capable of independently completing approved tasks or collaborating with other agents.

### Required agents

- Personal Assistant Agent.
- Morning Briefing Agent.
- Finance Agent.
- Investment Monitoring Agent.
- Research Agent.
- Coding Agent.
- Cyber Security Agent.
- Productivity Agent.
- System Monitoring Agent.
- Fitness Agent.
- News Agent.
- Document Agent.
- Automation Agent.

### Agent capabilities

- Task scheduling.
- Background processing.
- Agent collaboration.
- Task-specific model selection.
- Permission controls.
- Activity logs.
- Task progress tracking.
- Error recovery.
- Cancellation controls.
- User approval workflows.

Agents must not bypass application permissions or perform unauthorised sensitive actions.

## 14. Skills and Extensions Marketplace

Develop a modular extension system allowing additional capabilities to be installed without rebuilding the entire application.

### Marketplace capabilities

- Public skills library.
- Community-developed extensions.
- Custom Python skills.
- Skill installation and removal.
- Automatic dependency management.
- Skill updates.
- Skill permission management.
- Skill security verification.
- Skill sandboxing.
- Custom automation builder.
- Developer SDK.
- API documentation.

Third-party skills must not receive unrestricted access to personal information, financial data or computer resources.

Untrusted extensions must be isolated from the main application and granted only explicitly approved permissions.

## 15. Privacy and Security

Security must be incorporated throughout development rather than added only at the end.

Implement:

- Local-first processing.
- Encrypted sensitive local storage.
- Secure credential management.
- Application lock.
- Optional Windows Hello authentication.
- Microphone privacy controls.
- Camera privacy controls.
- Individual agent permissions.
- Cloud processing consent.
- Activity and audit logs.
- Data export.
- Data deletion.
- Offline privacy mode.
- Protection against malicious instructions embedded in documents, websites and emails.
- Confirmation for sensitive or irreversible actions.
- Secure application updates.
- Appropriate third-party dependency management.

Users must be able to see what information is accessed, processed locally or shared with external services.

Passwords, authentication tokens and API secrets must never be committed to GitHub or exposed unnecessarily to AI models.

## 16. User Interface

Design a premium, modern and futuristic Windows desktop interface consistent with the ARGUS brand.

### Required sections

- Dashboard.
- AI Chat.
- Voice Assistant.
- Daily Briefing.
- Finance.
- Investments.
- Global Intelligence.
- Research.
- Coding.
- Calendar.
- Tasks.
- System.
- Automations.
- Memory.
- Agents.
- Skills Marketplace.
- Integrations.
- Settings.

### Interface features

- Interactive charts.
- Real-time statistics.
- Subtle animations.
- Voice visualisation.
- Dark and light themes.
- Customisable dashboards.
- Compact floating assistant.
- System tray application.
- Keyboard shortcuts.
- Minimised always-available assistant mode.
- Responsive desktop layouts.
- Consistent navigation.
- Clear loading and error states.
- Accessible interface controls.

The application should feel like a unified personal intelligence command centre rather than a collection of unrelated tools.

## 17. Technical Requirements

### Application architecture

- Python-based Windows desktop application.
- PySide6 or an equivalent modern graphical framework.
- Modular and maintainable architecture.
- Separation of interface, business logic and external integrations.
- Local database.
- Semantic knowledge store.
- Asynchronous background processing.
- Local AI integration.
- Optional cloud AI providers.
- Secure API integration.
- Comprehensive error handling.
- Automated testing.
- Hardware-aware performance optimisation.
- Configurable external services.

### Distribution

- Windows executable.
- Windows installer.
- Portable version.
- Automatic application updates.
- GitHub Actions for automated testing and builds.
- Dependency installation scripts.
- Application launch scripts.
- Build scripts.
- Update scripts.

### Documentation

- README.md.
- SPECIFICATION.md.
- ROADMAP.md.
- CHANGELOG.md.
- AGENTS.md.
- PROGRESS.md.
- Developer documentation.
- API documentation.
- Integration setup instructions.
- Troubleshooting documentation.

### Required scripts

- INSTALL.bat.
- RUN.bat.
- BUILD.bat.
- UPDATE.bat.

## 18. Development Workflow

Development must follow ROADMAP.md through structured versions and milestones.

### Development requirements

- Use meaningful incremental Git commits.
- Implement genuine functional features.
- Maintain consistent architecture.
- Avoid unnecessary code duplication.
- Avoid unnecessary rewriting of existing functionality.
- Maintain backward compatibility where practical.
- Test each milestone before marking it complete.
- Resolve identified defects before progressing.
- Maintain accurate development progress records.
- Update documentation alongside implementation.
- Clearly document outstanding requirements.
- Preserve existing working functionality.

### Development efficiency

- Read the relevant specification and roadmap sections before implementing features.
- Use PROGRESS.md to resume development.
- Avoid repeatedly analysing unchanged files.
- Prefer targeted changes over unnecessary rewrites.
- Reuse existing components and services.
- Use automated tests to identify regressions.
- Continue through milestones without unnecessary interruptions.
- Request user assistance only when essential credentials, permissions, hardware or decisions are required.

## 19. Testing and Quality Assurance

Implement appropriate:

- Unit tests.
- Integration tests.
- Regression tests.
- User interface tests.
- Database tests.
- API integration tests.
- Permission and security tests.
- Performance tests.
- Windows build tests.
- Installation and update tests.

Test fixtures and mocked services may be used for automated testing but must never be presented as genuine working external integrations.

Features requiring external credentials or hardware must clearly state whether live testing has been completed.

## 20. Definition of Done

A feature may only be marked complete when:

- The required functionality is implemented.
- Relevant automated tests pass.
- Error handling is implemented.
- Appropriate security controls are present.
- Documentation is updated.
- Existing functionality has not been broken.
- Known limitations are documented.
- Changes are committed to version control.
- Any outstanding live integration verification is clearly identified.

The application must not be described as fully complete while essential requirements remain unimplemented or unverified.

## 21. Final Product Objective

ARGUS Assistant should become a reliable, secure, expandable personal intelligence system combining:

- Artificial intelligence.
- Natural voice interaction.
- Personal productivity.
- Financial management.
- Investment monitoring.
- Global intelligence.
- Predictive analytics.
- Research.
- Software development.
- Computer automation.
- Personal memory.
- Specialist AI agents.
- ARGUS ecosystem integration.
- Community-developed extensions.

The final product should provide a unified, premium Windows desktop experience capable of supporting everyday personal, technical and financial activities through one intelligent application.

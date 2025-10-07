import { Controller, Post, Body } from '@nestjs/common';
import { AiService } from './ai.service';

@Controller('api/ai')
export class AiController {
  constructor(private readonly ai: AiService) {}

  @Post('chat')
  chat(@Body() body: any) {
    return this.ai.chat(body);
  }

  @Post('profile')
  profile(@Body() body: any) {
    return this.ai.generateProfile(body);
  }
}
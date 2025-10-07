import { Injectable } from '@nestjs/common';
import axios from 'axios';

@Injectable()
export class AiService {
  private base = process.env.AI_CORE_URL || 'http://localhost:8000';

  async chat(body: any) {
    const res = await axios.post(`${this.base}/chat`, body);
    return res.data;
  }

  async generateProfile(body: any) {
    const res = await axios.post(`${this.base}/profile/generate`, body);
    return res.data;
  }
}
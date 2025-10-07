import { AiService } from './ai.service';
export declare class AiController {
    private readonly ai;
    constructor(ai: AiService);
    chat(body: any): Promise<any>;
    profile(body: any): Promise<any>;
}
